"""Minimal in-memory stand-in for the Supabase client used in endpoint tests.

It mimics the real postgrest behaviour that matters for authorization:
`.single()` raises APIError(code=PGRST116) when no row matches.
This is a MOCK. It proves Python logic only, not real Postgres/RLS behaviour.
"""
from types import SimpleNamespace
from postgrest.exceptions import APIError


class _Query:
    def __init__(self, store, name):
        self.store, self.name = store, name
        self.filters, self._single, self._insert, self._update, self._limit = [], False, None, None, None

    def select(self, *_a, **_k): return self
    def insert(self, row): self._insert = row; return self
    def update(self, row): self._update = row; return self
    def upsert(self, *_a, **_k): return self
    def eq(self, k, v): self.filters.append((k, v)); return self
    def order(self, *_a, **_k): return self
    def limit(self, n): self._limit = n; return self
    def single(self): self._single = True; return self

    def execute(self):
        rows = self.store.setdefault(self.name, [])
        if self._insert is not None:
            rows.append(dict(self._insert))
            return SimpleNamespace(data=[self._insert])
        out = [r for r in rows if all(r.get(k) == v for k, v in self.filters)]
        if self._update is not None:
            for row in out:
                row.update(self._update)
            return SimpleNamespace(data=out)
        if self._limit:
            out = out[: self._limit]
        if self._single:
            if not out:
                raise APIError({"message": "no rows", "code": "PGRST116", "hint": None, "details": None})
            return SimpleNamespace(data=out[0])
        return SimpleNamespace(data=out)


class FakeDB:
    def __init__(self):
        self.store = {}

    def table(self, name): return _Query(self.store, name)
    def rpc(self, *_a, **_k): return SimpleNamespace(execute=lambda: SimpleNamespace(data=None))
