#!/usr/bin/env python3
"""Calibrate SEMANTIC_MATCH_THRESHOLD with REAL embeddings (needs GEMINI_API_KEY).

pairs.json: [{"student": "...", "expected": "...", "should_accept": true}, ...]
Include many should_accept=false pairs, especially OPPOSITES and near-misses. Prints similarity per
pair and the lowest safe threshold (above every should_accept=false pair). Review before enabling.
"""
import json
import sys
sys.path.insert(0, ".")
from app.services.embedding_service import embedding_service
from app.services.semantic_matcher import cosine, negation_signature

if not embedding_service.is_real:
    sys.exit("GEMINI_API_KEY is not set: calibration needs real embeddings.")

pairs = json.load(open(sys.argv[1], encoding="utf-8"))
worst_reject, rows = 0.0, []
for p in pairs:
    sim = cosine(embedding_service.embed_text(p["student"], "SEMANTIC_SIMILARITY"),
                 embedding_service.embed_text(p["expected"], "SEMANTIC_SIMILARITY"))
    blocked = negation_signature(p["student"]) != negation_signature(p["expected"])
    rows.append((sim, p, blocked))
    if not p["should_accept"] and not blocked:
        worst_reject = max(worst_reject, sim)
for sim, p, blocked in sorted(rows, key=lambda r: r[0]):
    print(f"{sim:.3f} accept={p['should_accept']!s:5} negation_blocked={blocked!s:5} | {p['student']} -> {p['expected']}")
print(f"\nHighest similarity among pairs that must be REJECTED (and not negation-blocked): {worst_reject:.3f}")
print(f"Pick SEMANTIC_MATCH_THRESHOLD above that, e.g. {min(0.99, worst_reject + 0.02):.2f}, then re-check accepted pairs.")
