import pytest
from fastapi import HTTPException
from app.services.quiz_engine import quiz_engine
from tests.fake_db import FakeDB

SAMPLE_TREE = {
    "topic": "شروط الصلاة",
    "madhhab": "hanbali",
    "nodes": [
        {"id": "root", "type": "topic_root", "label": "الصلاة", "category": "مبحث"},
        {"id": "cond_1", "type": "condition", "label": "طهارة الحدث", "category": "شرط صحة", "evidence": "لا يقبل الله صلاة بغير طهور", "book_name": "الروض المربع", "page_number": 128},
        {"id": "cond_2", "type": "condition", "label": "دخول الوقت", "category": "شرط وجوب", "evidence": "إن الصلاة كانت على المؤمنين كتاباً موقوتاً", "book_name": "الروض المربع", "page_number": 128}
    ],
    "edges": [
        {"id": "e1", "source": "root", "target": "cond_1"},
        {"id": "e2", "source": "root", "target": "cond_2"}
    ]
}

def test_zero_answer_leakage_in_visual_quiz():
    quiz = quiz_engine.create_visual_quiz(
        tree_id="tree_test_1",
        user_id="user_test_1",
        tree_data=SAMPLE_TREE
    )
    assert quiz.total_questions > 0
    masked_nodes = [n for n in quiz.nodes if n.is_masked]
    assert len(masked_nodes) > 0

    for m in masked_nodes:
        # Guarantee no leaks
        assert m.label == "[مخفي للاختبار]"
        assert m.evidence is None
        assert m.book_name is None
        assert m.page_number is None

def test_visual_quiz_maps_masked_ids_to_non_root_tree_nodes():
    quiz = quiz_engine.create_visual_quiz(
        tree_id="tree_test_mapping",
        user_id="user_test_mapping",
        tree_data=SAMPLE_TREE
    )

    assert {mapping.node_id for mapping in quiz.masked_nodes} == {"cond_1", "cond_2"}
    assert all(mapping.node_id != "root" for mapping in quiz.masked_nodes)
    assert {mapping.masked_node_id for mapping in quiz.masked_nodes} == {
        node.masked_node_id for node in quiz.nodes if node.is_masked
    }

def test_visual_quiz_rejects_tree_without_non_root_nodes():
    with pytest.raises(HTTPException) as exc_info:
        quiz_engine.create_visual_quiz(
            tree_id="tree_root_only",
            user_id="user_root_only",
            tree_data={
                "topic": "مبحث",
                "nodes": [{"id": "root", "type": "topic_root", "label": "مبحث"}],
                "edges": [],
            }
        )

    assert exc_info.value.status_code == 422


def test_duplicate_submission_prevention():
    quiz = quiz_engine.create_visual_quiz(
        tree_id="tree_test_2",
        user_id="user_test_2",
        tree_data=SAMPLE_TREE
    )
    masked_node = next(n for n in quiz.nodes if n.is_masked)

    # First submission succeeds
    res1 = quiz_engine.verify_visual_answer(
        session_id=quiz.quiz_session_id,
        user_id="user_test_2",
        masked_node_id=masked_node.id,
        user_answer="طهارة الحدث"
    )
    assert res1 is not None

    # Duplicate submission on same node must raise 409 Conflict
    with pytest.raises(HTTPException) as exc_info:
        quiz_engine.verify_visual_answer(
            session_id=quiz.quiz_session_id,
            user_id="user_test_2",
            masked_node_id=masked_node.id,
            user_answer="طهارة الحدث"
        )
    assert exc_info.value.status_code == 409


def test_visual_quiz_records_mistakes_and_updates_progress(monkeypatch):
    db = FakeDB()
    db.store["student_progress"] = [{
        "user_id": "progress-test-user",
        "quizzes_taken_count": 0,
        "correct_answers_count": 0,
        "total_answers_count": 0,
    }]
    monkeypatch.setattr("app.services.quiz_engine.get_supabase_admin", lambda: db)
    monkeypatch.setattr("app.services.quiz_engine.semantic_match", lambda *_args: (False, 0.0))

    quiz = quiz_engine.create_visual_quiz(
        tree_id="tree-progress-test",
        user_id="progress-test-user",
        tree_data=SAMPLE_TREE,
    )
    masked_nodes = [node for node in quiz.nodes if node.is_masked]
    assert len(masked_nodes) == 2

    wrong = quiz_engine.verify_visual_answer(
        quiz.quiz_session_id, "progress-test-user", masked_nodes[0].id, "إجابة خاطئة للاختبار"
    )
    correct = quiz_engine.verify_visual_answer(
        quiz.quiz_session_id, "progress-test-user", masked_nodes[1].id, "دخول الوقت"
    )

    assert wrong.is_correct is False
    assert wrong.mistake_logged is True
    assert correct.is_correct is True
    assert correct.session_completed is True
    assert len(db.store["student_mistakes"]) == 1
    progress = db.store["student_progress"][0]
    assert progress["quizzes_taken_count"] == 1
    assert progress["correct_answers_count"] == 1
    assert progress["total_answers_count"] == 2
    assert progress["last_active_at"]
