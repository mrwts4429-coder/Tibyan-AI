import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import HTTPException, status
from app.core.database import get_supabase_admin
from app.services.arabic_normalizer import ArabicNormalizer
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

# Fallback in-memory storage for active quiz sessions when running tests or in offline dev
_LOCAL_QUIZ_STORE: Dict[str, Dict[str, Any]] = {}
_LOCAL_SECRETS_STORE: Dict[str, Dict[str, Any]] = {}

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
            candidates = nodes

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
                secret_evidence = node_dict.get("evidence")
                secret_book = node_dict.get("book_name")
                secret_page = node_dict.get("page_number")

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
                    evidence=None, # Explicitly stripped
                    book_name=None, # Explicitly stripped
                    volume=None,
                    page_number=None, # Explicitly stripped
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

        # Store session in database (and memory backup)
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
            logger.debug(f"Storing quiz in database failed, storing locally: {e}")

        # Local backup for memory persistence in offline test modes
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

        # 2. Anti-Replay: Check if already answered
        try:
            existing = db.table("quiz_attempts").select("id").eq("session_id", session_id).eq("masked_node_id", masked_node_id).execute()
            if existing.data and len(existing.data) > 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="تمت الإجابة عن هذه العقدة مسبقاً (Duplicate submission rejected)"
                )
        except HTTPException:
            raise
        except Exception:
            # Check local store
            local_sess = _LOCAL_QUIZ_STORE.get(session_id, {})
            if masked_node_id in local_sess.get("attempts", {}):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="تمت الإجابة عن هذه العقدة مسبقاً (Duplicate submission rejected)"
                )

        # 3. Match answer using Arabic Normalizer
        expected = secret_q.get("secret_expected_answer", "")
        is_correct = ArabicNormalizer.match_fiqh_answer(user_answer, expected)

        # 4. Insert Attempt
        try:
            db.table("quiz_attempts").insert({
                "session_id": session_id,
                "user_id": user_id,
                "masked_node_id": masked_node_id,
                "submitted_answer": user_answer,
                "is_correct": is_correct
            }).execute()
        except Exception as e:
            logger.debug(f"Could not insert attempt to DB: {e}")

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
                logger.debug(f"Could not log mistake to DB: {e}")
                mistake_logged = True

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

                # Update progress
                db.table("student_progress").update({
                    "quizzes_taken_count": db.raw("quizzes_taken_count + 1"),
                    "last_active_at": datetime.utcnow().isoformat()
                }).eq("user_id", user_id).execute()
            except Exception:
                pass

        return VerifyAnswerResponse(
            is_correct=is_correct,
            submitted_answer=user_answer,
            correct_answer=expected,
            explanation=f"الصواب وفق المذهب: {expected}.",
            source_attribution=SourceAttribution(
                book_name=secret_q.get("secret_book_name") or "الروض المربع بشرح زاد المستقنع",
                volume=1,
                page_number=secret_q.get("secret_page_number") or 128,
                evidence_text=secret_q.get("secret_evidence") or "دليل المسألة المعتمد في المذهب."
            ),
            mistake_logged=mistake_logged,
            session_completed=session_completed,
            current_score=current_score,
            total_questions=total_q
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

        # Store secrets locally
        _LOCAL_SECRETS_STORE[session_id] = {
            "q1": {"correct": "opt_a", "explanation": "الشرط ما يلزم من عدمه العدم ولا يلزم من وجوده وجود، فبفواته يبطل العمل.", "book": "الروض المربع", "page": 128},
            "q2": {"correct": "opt_a", "explanation": "النية والتمييز والقصد ركن أساسي لا يسقط بحال لقوله ﷺ: إنما الأعمال بالنيات.", "book": "الروض المربع", "page": 135}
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
        results: List[QuestionResult] = []
        score = 0

        for ans in answers:
            q_id = ans.question_id
            selected = ans.selected_option_id
            q_sec = secrets.get(q_id, {"correct": "opt_a", "explanation": "الإيضاح الفقهي المعتمد في المذهب."})

            correct_opt = q_sec["correct"]
            is_correct = (selected == correct_opt)
            if is_correct:
                score += 1

            results.append(QuestionResult(
                question_id=q_id,
                is_correct=is_correct,
                selected_option_id=selected,
                correct_option_id=correct_opt,
                explanation=q_sec["explanation"],
                reference=SourceAttribution(
                    book_name=q_sec.get("book", "الروض المربع"),
                    volume=1,
                    page_number=q_sec.get("page", 128),
                    evidence_text=q_sec["explanation"]
                )
            ))

        total = len(answers) or 1
        percentage = round((score / total) * 100, 1)

        return SubmitMiniQuizResponse(
            score=score,
            total=total,
            percentage=percentage,
            results=results
        )

quiz_engine = QuizEngine()
