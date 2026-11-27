"""The static mini quiz must not claim a source it does not have."""
from types import SimpleNamespace

from app.services import quiz_engine as qe

engine = qe.quiz_engine
TREE = {"topic": "test topic", "madhhab": "hanbali"}


class _Query:
    def __getattr__(self, name):
        return lambda *a, **k: self

    def execute(self):
        return SimpleNamespace(data=[])


class _DB:
    def table(self, name):
        return _Query()


def test_mini_quiz_does_not_invent_a_source(monkeypatch):
    monkeypatch.setattr(qe, "settings", SimpleNamespace(ENVIRONMENT="production"))
    monkeypatch.setattr(qe, "get_supabase_admin", lambda: _DB())

    resp = engine.create_mini_quiz("t1", "u1", TREE)
    assert resp.content_status == "DEMO_DATA"

    answers = [SimpleNamespace(question_id=q, selected_option_id="opt_a") for q in ("q1", "q2")]
    out = engine.submit_mini_quiz(resp.quiz_session_id, "u1", answers)
    assert out.score == 2
    for r in out.results:
        assert r.reference is None
        assert r.source_verified is False
