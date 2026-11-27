"""Tests for AI explanation + semantic matching. Gemini/embeddings are MOCKED (no network, no key).
They prove the guard rails and fallbacks, not real model quality."""
import pytest
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
from app.services import semantic_matcher as sm
from app.services.ai_feedback_service import ai_feedback_service, is_safe_output
from app.services.quiz_engine import quiz_engine, _LOCAL_QUIZ_STORE
from app.schemas.quiz import UserAnswerItem

SRC = "السؤال: x\nالخيار: الصحة مع الكراهة\nالتفسير المعتمد: الشرط ما يلزم من عدمه العدم. صفحة 128"


def fake_client(text=None, exc=None):
    c = MagicMock()
    if exc:
        c.models.generate_content.side_effect = exc
    else:
        c.models.generate_content.return_value = SimpleNamespace(text=text)
    return c


# ---------- Task 1: AI explanation ----------
def test_safety_check_rules():
    assert is_safe_output("لأن الشرط يبطل العمل بفواته", SRC)
    assert not is_safe_output("", SRC)
    assert not is_safe_output("أ" * 501, SRC)
    assert not is_safe_output("ذكره في صفحة 999", SRC)       # invented page number
    assert is_safe_output("ذكره في صفحة ١٢٨", SRC)           # number from the source is fine
    assert not is_safe_output("- نقطة\n* نقطة", SRC)


def test_no_client_returns_static():
    with patch.object(ai_feedback_service, "client", None):
        assert ai_feedback_service.explain_wrong_option("q", "a", "b", "ثابت") == ("ثابت", "STATIC")


def test_good_ai_text_used():
    with patch.object(ai_feedback_service, "client", fake_client("لأن الشرط يلزم من عدمه العدم.")):
        text, src = ai_feedback_service.explain_wrong_option("q", "a", "b", "ثابت")
    assert src == "AI" and text.startswith("لأن")


@pytest.mark.parametrize("bad", ["", "صفحة 999 من الكتاب", "ك" * 600, None])
def test_bad_ai_text_falls_back(bad):
    with patch.object(ai_feedback_service, "client", fake_client(bad)):
        assert ai_feedback_service.explain_wrong_option("q", "a", "b", "ثابت") == ("ثابت", "STATIC")


def test_ai_exception_falls_back():
    with patch.object(ai_feedback_service, "client", fake_client(exc=RuntimeError("boom"))):
        assert ai_feedback_service.explain_wrong_option("q", "a", "b", "ثابت") == ("ثابت", "STATIC")


def _mini(user="u1"):
    q = quiz_engine.create_mini_quiz("tree", user, {"topic": "الوضوء", "madhhab": "hanbali"})
    return q.quiz_session_id


def test_mini_wrong_answer_gets_ai_text_correct_keeps_static():
    sid = _mini()
    ans = [UserAnswerItem(question_id="q1", selected_option_id="opt_b"),
           UserAnswerItem(question_id="q2", selected_option_id="opt_a")]
    with patch.object(ai_feedback_service, "client", fake_client("لأن الشرط يبطل العمل بفواته.")):
        res = quiz_engine.submit_mini_quiz(sid, "u1", ans)
    r1, r2 = res.results
    assert (r1.is_correct, r1.explanation_source) == (False, "AI")
    assert (r2.is_correct, r2.explanation_source) == (True, "STATIC")
    assert res.score == 1


def test_mini_unknown_or_repeated_question_never_correct():
    sid = _mini()
    ans = [UserAnswerItem(question_id="zzz", selected_option_id="opt_a"),
           UserAnswerItem(question_id="q1", selected_option_id="opt_a"),
           UserAnswerItem(question_id="q1", selected_option_id="opt_a")]
    res = quiz_engine.submit_mini_quiz(sid, "u1", ans)
    assert res.score == 1 and res.total == 1 and len(res.results) == 1


def test_mini_second_submit_rejected():
    sid = _mini()
    quiz_engine.submit_mini_quiz(sid, "u1", [UserAnswerItem(question_id="q1", selected_option_id="opt_a")])
    with pytest.raises(HTTPException) as e:
        quiz_engine.submit_mini_quiz(sid, "u1", [UserAnswerItem(question_id="q1", selected_option_id="opt_a")])
    assert e.value.status_code == 409


# ---------- Task 2: semantic matching ----------
def vec_service(sim_pair, real=True):
    """Embedding stub: returns two vectors with a chosen cosine similarity."""
    import math
    a = [1.0, 0.0]
    b = [sim_pair, math.sqrt(max(0.0, 1 - sim_pair ** 2))]
    calls = []

    def embed(text, task_type="RETRIEVAL_DOCUMENT"):
        calls.append(text)
        return a if len(calls) % 2 == 1 else b
    return SimpleNamespace(is_real=real, embed_text=embed, calls=calls)


def enabled(**kw):
    return patch.multiple(sm.settings, SEMANTIC_MATCH_ENABLED=True, SEMANTIC_MATCH_THRESHOLD=0.9, **kw)


def test_disabled_by_default():
    assert sm.settings.SEMANTIC_MATCH_ENABLED is False
    assert sm.semantic_match("طهارة", "الطهارة من الحدث") == (False, 0.0)


def test_high_similarity_accepted_low_rejected():
    with enabled(), patch.object(sm, "embedding_service", vec_service(0.95)):
        assert sm.semantic_match("إزالة الحدث", "رفع الحدث")[0] is True
    with enabled(), patch.object(sm, "embedding_service", vec_service(0.6)):
        assert sm.semantic_match("إزالة الحدث", "رفع الحدث")[0] is False


def test_negation_mismatch_rejected_without_calling_embeddings():
    svc = vec_service(0.99)
    with enabled(), patch.object(sm, "embedding_service", svc):
        assert sm.semantic_match("يبطل الصلاة", "يصح الصلاة")[0] is False  # one side has a negation cue
    assert svc.calls == []


def test_fake_dev_embeddings_never_used():
    with enabled(), patch.object(sm, "embedding_service", vec_service(0.99, real=False)):
        assert sm.semantic_match("أ", "ب") == (False, 0.0)


def test_embedding_error_keeps_string_result():
    svc = SimpleNamespace(is_real=True, embed_text=MagicMock(side_effect=RuntimeError("x")))
    with enabled(), patch.object(sm, "embedding_service", svc):
        assert sm.semantic_match("أ", "ب") == (False, 0.0)


def test_visual_verify_semantic_upgrade_and_label():
    tree = {"topic": "t", "madhhab": "hanbali", "nodes": [
        {"id": "root", "type": "topic_root", "label": "ر", "category": "مبحث"},
        {"id": "c1", "type": "condition", "label": "رفع الحدث", "category": "شرط"}], "edges": []}
    quiz = quiz_engine.create_visual_quiz("t", "u9", tree)
    m = next(n for n in quiz.nodes if n.is_masked)
    with enabled(), patch.object(sm, "embedding_service", vec_service(0.95)):
        res = quiz_engine.verify_visual_answer(quiz.quiz_session_id, "u9", m.id, "إزالة الحدث")
    assert res.is_correct is True and res.match_method == "SEMANTIC"
