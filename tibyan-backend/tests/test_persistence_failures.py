"""Production save-failure behaviour of quiz_engine (mini quiz).

In production a failed DB save must raise 503 and leave nothing marked as completed,
so the student can simply try again. In development the in-memory fallback stays.
"""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.services import quiz_engine as qe

engine = qe.quiz_engine
TREE = {"topic": "test topic", "madhhab": "hanbali"}


class _Query:
    def __init__(self, fail):
        self.fail = fail

    def insert(self, *a, **k):
        return self

    def update(self, *a, **k):
        return self

    def select(self, *a, **k):
        return self

    def eq(self, *a, **k):
        return self

    def single(self):
        return self

    def execute(self):
        if self.fail:
            raise RuntimeError("db down")
        return SimpleNamespace(data=[])


class _DB:
    def __init__(self, fail=False):
        self.fail = fail

    def table(self, name):
        return _Query(self.fail)


def _setup(monkeypatch, env, fail):
    monkeypatch.setattr(qe, "settings", SimpleNamespace(ENVIRONMENT=env))
    monkeypatch.setattr(qe, "get_supabase_admin", lambda: _DB(fail))


def _correct_answers():
    return [
        SimpleNamespace(question_id="q1", selected_option_id="opt_a"),
        SimpleNamespace(question_id="q2", selected_option_id="opt_a"),
    ]


def test_create_mini_quiz_production_db_failure_returns_503(monkeypatch):
    _setup(monkeypatch, "production", fail=True)
    with pytest.raises(HTTPException) as exc:
        engine.create_mini_quiz("t1", "u1", TREE)
    assert exc.value.status_code == 503
    assert exc.value.detail == qe.SAVE_FAILED_DETAIL


def test_create_mini_quiz_development_db_failure_still_works(monkeypatch):
    _setup(monkeypatch, "development", fail=True)
    resp = engine.create_mini_quiz("t1", "u1", TREE)
    assert len(resp.questions) == 2


def test_submit_mini_quiz_failed_save_lets_student_retry(monkeypatch):
    # Start the quiz while the DB is healthy
    _setup(monkeypatch, "production", fail=False)
    session_id = engine.create_mini_quiz("t1", "u1", TREE).quiz_session_id

    # First submit: the DB goes down -> 503, session must NOT be marked completed
    _setup(monkeypatch, "production", fail=True)
    with pytest.raises(HTTPException) as exc:
        engine.submit_mini_quiz(session_id, "u1", _correct_answers())
    assert exc.value.status_code == 503
    assert qe._LOCAL_QUIZ_STORE[session_id]["status"] == "IN_PROGRESS"

    # Retry: the DB is back -> succeeds, not rejected as a duplicate
    _setup(monkeypatch, "production", fail=False)
    result = engine.submit_mini_quiz(session_id, "u1", _correct_answers())
    assert result.score == 2
    assert qe._LOCAL_QUIZ_STORE[session_id]["status"] == "COMPLETED"

    # A second submit after success is still rejected
    with pytest.raises(HTTPException) as exc:
        engine.submit_mini_quiz(session_id, "u1", _correct_answers())
    assert exc.value.status_code == 409
