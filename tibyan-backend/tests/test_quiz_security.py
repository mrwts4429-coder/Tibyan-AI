import pytest
from fastapi import HTTPException
from app.services.quiz_engine import quiz_engine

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
