import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import HTTPException, status
from app.core.config import settings
from app.core.database import get_supabase_admin
from app.services.arabic_normalizer import ArabicNormalizer
from app.services.semantic_matcher import semantic_match
from app.services.ai_feedback_service import ai_feedback_service
from app.schemas.quiz import (
    VisualQuizStartResponse,
    VerifyAnswerResponse,
    SourceAttribution,
    MiniQuizResponse,
    MiniQuizQuestion,
    MiniQuizOption,
    SubmitMiniQuizResponse,
    QuestionResult
)
from app.schemas.tree import KnowledgeNode, KnowledgeEdge

logger = logging.getLogger(__name__)

# In-memory stores: the only place answer keys live for mini quizzes, and an offline fallback
# for visual quizzes in development/tests.
_LOCAL_QUIZ_STORE: Dict[str, Dict[str, Any]] = {}
_LOCAL_SECRETS_STORE: Dict[str, Dict[str, Any]] = {}

SAVE_FAILED_DETAIL = "تعذّر حفظ إجابتك حالياً، حاول مرة أخرى بعد قليل"


def _is_development() -> bool:
    return str(getattr(settings, "ENVIRONMENT", "production")).lower() == "development"


def _persistence_failed(what: str, exc: Exception) -> None:
    """Outside development a failed save is an error for the student, never a silent in-memory fallback."""
    logger.error(f"{what} failed: {exc}")
    if not _is_development():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=SAVE_FAILED_DETAIL
        )


class QuizEngine:
    def create_visual_quiz(
        self,
        tree_id: str,
        user_id: str,
        tree_data: Dict[str, Any]
    ) -> VisualQuizStartResponse:
        nodes = tree_data.get("nodes", [])
        edges = tree_data.get("edges", [])

        # Choose maskable nodes (exclude topic_root)
        candidates = [n for n in nodes if n.get("type") != "topic_root"]
        if not candidates:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="لا توجد عقدة فرعية قابلة للاختبار في هذه الشجرة"
            )

        # Select 1 or 2 nodes to mask
        target_nodes = candidates[:2] if len(candidates) >= 2 else candidates[:1]

        session_id = str(uuid.uuid4())
        expires_at = (datetime.utcnow() + timedelta(hours=2)).isoformat()

        masked_map: Dict[str, Dict[str, Any]] = {}
        masked_nodes_for_client: List[KnowledgeNode] = []

        for node_dict in nodes:
            is_target = any(t.get("id") == node_dict.get("id") for t in target_nodes)
            if is_target:
                masked_id = f"mask_{uuid.uuid4().hex[:6]}"
                secret_answer = node_dict.get("label", "")
                # Attribution is kept only for verified sources; unverified nodes never show a book or page.
                is_verified = node_dict.get("source_status") == "VERIFIED_CORPUS"
                secret_evidence = node_dict.get("evidence") if is_verified else None
                secret_book = node_dict.get("book_name") if is_verified else None
                secret_page = node_dict.get("page_number") if is_verified else None

                masked_map[masked_id] = {
                    "target_node_id": node_dict.get("id"),
                    "masked_node_id": masked_id,
                    "secret_expected_answer": secret_answer,
                    "secret_evidence": secret_evidence,
                    "secret_book_name": secret_book,
                    "secret_page_number": secret_page,
                    "category": node_dict.get("category", "مسألة فقهية")
                }

                # Construct client-safe node: Zero leaks of answer/evidence/pages!
                masked_node = KnowledgeNode(
                    id=masked_id,
                    type="masked_quiz_node",
                    label="[مخفي للاختبار]",
                    category=node_dict.get("category", "مسألة فقهية"),
                    source_status=node_dict.get("source_status", "DEMO_DATA"),
                    evidence=None,  # Explicitly stripped
                    book_name=None,  # Explicitly stripped
                    volume=None,
                    page_number=None,  # Explicitly stripped
                    position=node_dict.get("position"),
                    is_masked=True,
                    masked_node_id=masked_id,
                    prompt_question=f"ما هو هذا الـ ({node_dict.get('category', 'عنصر')}) في هذه المسألة وفق المذهب؟"
                )
                masked_nodes_for_client.append(masked_node)
            else:
                masked_nodes_for_client.append(KnowledgeNode(**node_dict))

        # Remap edges targeting or originating from masked nodes
        updated_edges: List[KnowledgeEdge] = []
        for edge_dict in edges:
            source = edge_dict.get("source")
            target = edge_dict.get("target")
            for m_id, data in masked_map.items():
                if source == data["target_node_id"]:
                    source = m_id
                if target == data["target_node_id"]:
                    target = m_id
            updated_edges.append(KnowledgeEdge(
                id=edge_dict.get("id", str(uuid.uuid4())),
                source=source,
                target=target,
                label=edge_dict.get("label")
            ))

        # Store session in database. Outside development a failure here aborts the quiz start.
        db = get_supabase_admin()
        try:
            db.table("quiz_sessions").insert({
                "id": session_id,
                "user_id": user_id,
                "tree_id": tree_id,
                "quiz_type": "VISUAL_TREE",
                "status": "IN_PROGRESS",
                "total_questions": len(masked_map),
                "score": 0,
                "expires_at": expires_at
            }).execute()

            for m_id, data in masked_map.items():
                db.table("quiz_session_questions").insert({
                    "session_id": session_id,
                    "target_node_id": data["target_node_id"],
                    "masked_node_id": m_id,
                    "question_text": f"حدد مسمى هذا الحكم/الشرط: {data['category']}",
                    "secret_expected_answer": data["secret_expected_answer"],
                    "secret_evidence": data["secret_evidence"],
                    "secret_book_name": data["secret_book_name"],
                    "secret_page_number": data["secret_page_number"]
                }).execute()
        except Exception as e:
            _persistence_failed(f"Storing visual quiz (session={session_id})", e)

        # Local backup for memory persistence in offline dev/test modes
        _LOCAL_QUIZ_STORE[session_id] = {
            "user_id": user_id,
            "tree_id": tree_id,
            "topic": tree_data.get("topic", "مسألة فقهية"),
            "madhhab": tree_data.get("madhhab", "hanbali"),
            "status": "IN_PROGRESS",
            "total_questions": len(masked_map),
            "score": 0,
            "attempts": {}
        }
        _LOCAL_SECRETS_STORE[session_id] = masked_map

        return VisualQuizStartResponse(
            quiz_session_id=session_id,
            tree_id=tree_id,
            total_questions=len(masked_map),
            masked_nodes=[
                {
                    "node_id": data["target_node_id"],
                    "masked_node_id": masked_id,
                }
                for masked_id, data in masked_map.items()
            ],
            nodes=masked_nodes_for_client,
            edges=updated_edges
        )

    def verify_visual_answer(
        self,
        session_id: str,
        user_id: str,
        masked_node_id: str,
        user_answer: str
    ) -> VerifyAnswerResponse:
        # 1. Fetch secret question from DB or local store
        db = get_supabase_admin()
        secret_q = None

        try:
            res = db.table("quiz_session_questions").select("*").eq("session_id", session_id).eq("masked_node_id", masked_node_id).single().execute()
            if res.data:
                secret_q = res.data
        except Exception:
            pass

        if not secret_q and session_id in _LOCAL_SECRETS_STORE:
            secret_q = _LOCAL_SECRETS_STORE[session_id].get(masked_node_id)

        if not secret_q:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="العقدة المقنعة غير موجودة في جلسة الاختبار هذه"
            )

        # 2. Anti-Replay: Check if already answered (local store ALWAYS checked first)
        local_sess = _LOCAL_QUIZ_STORE.get(session_id, {})
        if masked_node_id in local_sess.get("attempts", {}):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="تمت الإجابة عن هذه العقدة مسبقاً (Duplicate submission rejected)"
            )

        try:
            existing = db.table("quiz_attempts").select("id").eq("session_id", session_id).eq("masked_node_id", masked_node_id).execute()
            if existing.data and len(existing.data) > 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="تمت الإجابة عن هذه العقدة مسبقاً (Duplicate submission rejected)"
                )
        except HTTPException:
            raise
        except Exception as e:
            if _is_development():
                logger.warning(f"Anti-replay DB check unavailable, relying on local store: {e}")
            else:
                _persistence_failed("Anti-replay DB check", e)

        # 3. Match answer using Arabic Normalizer
        expected = secret_q.get("secret_expected_answer", "")
        is_correct = ArabicNormalizer.match_fiqh_answer(user_answer, expected)
        match_method = "NORMALIZED"
        if not is_correct:
            accepted, similarity = semantic_match(user_answer, expected)
            if accepted:
                is_correct, match_method = True, "SEMANTIC"
                logger.info(f"Semantic match accepted (similarity={similarity})")

        # 4. Insert Attempt. If this fails outside development the student retries:
        #    nothing has been counted yet, so no local state is touched before this point.
        try:
            db.table("quiz_attempts").insert({
                "session_id": session_id,
                "user_id": user_id,
                "masked_node_id": masked_node_id,
                "submitted_answer": user_answer,
                "is_correct": is_correct
            }).execute()
        except Exception as e:
            _persistence_failed(f"Inserting quiz attempt (session={session_id})", e)

        # Local attempt tracking
        if session_id in _LOCAL_QUIZ_STORE:
            _LOCAL_QUIZ_STORE[session_id]["attempts"][masked_node_id] = {
                "answer": user_answer,
                "is_correct": is_correct
            }
            if is_correct:
                _LOCAL_QUIZ_STORE[session_id]["score"] += 1

        # 5. Log mistake if incorrect
        mistake_logged = False
        topic = _LOCAL_QUIZ_STORE.get(session_id, {}).get("topic", "مسألة فقهية")
        madhhab = _LOCAL_QUIZ_STORE.get(session_id, {}).get("madhhab", "hanbali")

        if not is_correct:
            explanation = f"الصواب وفق المذهب هو: ({expected}). {secret_q.get('secret_evidence') or ''}"
            try:
                db.table("student_mistakes").insert({
                    "user_id": user_id,
                    "tree_id": _LOCAL_QUIZ_STORE.get(session_id, {}).get("tree_id", str(uuid.uuid4())),
                    "target_node_id": secret_q.get("target_node_id", "node"),
                    "topic": topic,
                    "madhhab": madhhab,
                    "user_answer": user_answer,
                    "correct_answer": expected,
                    "explanation": explanation,
                    "book_name": secret_q.get("secret_book_name"),
                    "page_number": secret_q.get("secret_page_number"),
                    "is_resolved": False
                }).execute()
                mistake_logged = True
            except Exception as e:
                # Secondary data: do not fail the answer, but never claim it was logged.
                logger.error(f"Could not log mistake to DB (session={session_id}): {e}")
                mistake_logged = False

        # 6. Check if session completed
        total_q = _LOCAL_QUIZ_STORE.get(session_id, {}).get("total_questions", 1)
        current_attempts_count = len(_LOCAL_QUIZ_STORE.get(session_id, {}).get("attempts", {}))
        session_completed = current_attempts_count >= total_q
        current_score = _LOCAL_QUIZ_STORE.get(session_id, {}).get("score", 1 if is_correct else 0)

        if session_completed:
            try:
                db.table("quiz_sessions").update({
                    "status": "COMPLETED",
                    "score": current_score
                }).eq("id", session_id).execute()
            except Exception as e:
                logger.error(f"Could not mark quiz session completed (session={session_id}): {e}")

        try:
            progress_res = (
                db.table("student_progress")
                .select("quizzes_taken_count, correct_answers_count, total_answers_count")
                .eq("user_id", user_id)
                .single()
                .execute()
            )
            progress = progress_res.data
            if not isinstance(progress, dict):
                raise RuntimeError("Student progress row is missing")

            progress_update = {
                "correct_answers_count": progress.get("correct_answers_count", 0) + int(is_correct),
                "total_answers_count": progress.get("total_answers_count", 0) + 1,
                "last_active_at": datetime.utcnow().isoformat(),
            }
            if session_completed:
                progress_update["quizzes_taken_count"] = progress.get("quizzes_taken_count", 0) + 1

            db.table("student_progress").update(progress_update).eq("user_id", user_id).execute()
        except Exception as e:
            logger.error(f"Could not update student progress (user={user_id}): {e}")

        # No invented source: a book and page are shown only when the node really carries them.
        book = secret_q.get("secret_book_name")
        page = secret_q.get("secret_page_number")
        attribution = None
        if book and page:
            attribution = SourceAttribution(
                book_name=book,
                page_number=page,
                evidence_text=secret_q.get("secret_evidence"),
            )

        return VerifyAnswerResponse(
            is_correct=is_correct,
            submitted_answer=user_answer,
            correct_answer=expected,
            explanation=f"الصواب وفق المذهب: {expected}.",
            source_attribution=attribution,
            source_verified=attribution is not None,
            mistake_logged=mistake_logged,
            session_completed=session_completed,
            current_score=current_score,
            total_questions=total_q,
            match_method=match_method
        )

    def create_mini_quiz(self, tree_id: str, user_id: str, tree_data: Dict[str, Any]) -> MiniQuizResponse:
        session_id = str(uuid.uuid4())
        topic = tree_data.get("topic", "المسألة الفقهية")

        # Create 2 questions with multiple choices
        questions = [
            MiniQuizQuestion(
                question_id="q1",
                question_text=f"في باب ({topic})، ما الحكم المعتمد عند تخلف أحد الشروط؟",
                options=[
                    MiniQuizOption(option_id="opt_a", text="بطلان العمل وعدم إجزائه"),
                    MiniQuizOption(option_id="opt_b", text="الصحة مع الكراهة"),
                    MiniQuizOption(option_id="opt_c", text="الإجزاء مع وجوب سجود السهو"),
                    MiniQuizOption(option_id="opt_d", text="الاستحباب دون الإيجاب")
                ]
            ),
            MiniQuizQuestion(
                question_id="q2",
                question_text="أيّ من الآتي يُعد من أركان العمل التي لا تسقط بحال سهواً ولا عمداً؟",
                options=[
                    MiniQuizOption(option_id="opt_a", text="نية العبادة والقصد إليها"),
                    MiniQuizOption(option_id="opt_b", text="التنفل بعدها"),
                    MiniQuizOption(option_id="opt_c", text="تقديم غير المستحب"),
                    MiniQuizOption(option_id="opt_d", text="التأخير لغير عذر")
                ]
            )
        ]

        option_texts = {q.question_id: {o.option_id: o.text for o in q.options} for q in questions}
        question_texts = {q.question_id: q.question_text for q in questions}

        # DB session row first (ownership checks depend on it). Outside development a failure aborts.
        try:
            get_supabase_admin().table("quiz_sessions").insert({
                "id": session_id,
                "user_id": user_id,
                "tree_id": tree_id,
                "quiz_type": "MINI_MCQ",
                "status": "IN_PROGRESS",
                "total_questions": len(questions),
                "score": 0,
                "expires_at": (datetime.utcnow() + timedelta(hours=2)).isoformat()
            }).execute()
        except Exception as e:
            _persistence_failed(f"Storing mini quiz session (session={session_id})", e)

        # Answer keys live in memory only
        _LOCAL_SECRETS_STORE[session_id] = {
            "q1": {"correct": "opt_a", "explanation": "الشرط ما يلزم من عدمه العدم ولا يلزم من وجوده وجود، فبفواته يبطل العمل.", "options": option_texts["q1"], "question": question_texts["q1"]},
            "q2": {"correct": "opt_a", "explanation": "النية والتمييز والقصد ركن أساسي لا يسقط بحال لقوله ﷺ: إنما الأعمال بالنيات.", "options": option_texts["q2"], "question": question_texts["q2"]}
        }
        _LOCAL_QUIZ_STORE[session_id] = {
            "user_id": user_id,
            "tree_id": tree_id,
            "topic": topic,
            "madhhab": tree_data.get("madhhab", "hanbali"),
            "status": "IN_PROGRESS",
            "total_questions": len(questions),
            "score": 0
        }

        return MiniQuizResponse(
            quiz_session_id=session_id,
            content_status="DEMO_DATA",  # static sample questions, not tied to a verified source
            tree_id=tree_id,
            questions=questions
        )

    def submit_mini_quiz(
        self,
        session_id: str,
        user_id: str,
        answers: List[Any]
    ) -> SubmitMiniQuizResponse:
        secrets = _LOCAL_SECRETS_STORE.get(session_id, {})
        local_sess = _LOCAL_QUIZ_STORE.get(session_id)
        if local_sess is not None and local_sess.get("status") == "COMPLETED":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="تم تسليم هذا الاختبار مسبقاً (Duplicate submission rejected)"
            )

        if not secrets:
            # Answer keys are memory-only: after a restart the session cannot be graded.
            # Say so instead of returning a misleading 0 score.
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="انتهت جلسة الاختبار، يرجى بدء اختبار جديد"
            )

        results: List[QuestionResult] = []
        score = 0
        seen = set()

        for ans in answers:
            q_id = ans.question_id
            selected = ans.selected_option_id
            q_sec = secrets.get(q_id)
            if q_sec is None or q_id in seen:
                # Unknown or repeated question id is never graded as correct
                continue
            seen.add(q_id)

            correct_opt = q_sec["correct"]
            is_correct = (selected == correct_opt)
            explanation, expl_source = q_sec["explanation"], "STATIC"
            if is_correct:
                score += 1
            else:
                opts = q_sec.get("options", {})
                explanation, expl_source = ai_feedback_service.explain_wrong_option(
                    question_text=q_sec.get("question", ""),
                    selected_text=opts.get(selected, ""),
                    correct_text=opts.get(correct_opt, ""),
                    grounded_explanation=q_sec["explanation"],
                )

            results.append(QuestionResult(
                question_id=q_id,
                is_correct=is_correct,
                selected_option_id=selected,
                correct_option_id=correct_opt,
                explanation=explanation,
                explanation_source=expl_source,
                reference=None,  # static demo question: no verified source to cite
                source_verified=False
            ))

        total = len(results) or 1
        percentage = round((score / total) * 100, 1)

        # Persist the result BEFORE marking the session completed locally, so that a failed save
        # (outside development) lets the student submit again.
        try:
            get_supabase_admin().table("quiz_sessions").update({
                "status": "COMPLETED",
                "score": score
            }).eq("id", session_id).execute()
        except Exception as e:
            _persistence_failed(f"Saving mini quiz result (session={session_id})", e)

        if local_sess is not None:
            local_sess["status"] = "COMPLETED"
            local_sess["score"] = score

        return SubmitMiniQuizResponse(
            score=score,
            total=total,
            percentage=percentage,
            results=results
        )

quiz_engine = QuizEngine()
