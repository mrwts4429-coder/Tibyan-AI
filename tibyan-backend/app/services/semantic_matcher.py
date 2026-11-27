"""Semantic check of a student's free-text answer (Visual Recall Mode).

IMPORTANT design limits (embeddings are NOT fiqh-aware):
- Embeddings rate opposites as very similar ("ستر العورة" vs "كشف العورة"). So we only ever UPGRADE
  a wrong-by-string answer to correct, and only when ALL hold:
    1. real embeddings are available (never the random dev fallback),
    2. cosine similarity >= SEMANTIC_MATCH_THRESHOLD,
    3. negation/prohibition cue words agree on both sides.
- Disabled by default (SEMANTIC_MATCH_ENABLED=false) until the threshold is calibrated on real
  student answers (see scripts/calibrate_semantic.py).
"""
import logging
import math
import re
from typing import List, Tuple
from app.core.config import settings
from app.services.arabic_normalizer import ArabicNormalizer
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

NEGATION_CUES = {"لا", "لم", "لن", "ليس", "غير", "عدم", "بدون", "دون", "بلا", "يحرم", "حرام", "محرم",
                 "يبطل", "مبطل", "ممنوع", "يمنع", "مانع", "تسقط", "لايجوز", "يكره", "مكروه"}


def _tokens(text: str) -> set:
    t = ArabicNormalizer.clean_tashkeel_and_tatweel(text)
    t = ArabicNormalizer.normalize_alef_and_hamza(t)
    return set(re.findall(r"[\u0621-\u064A]+", t))


def negation_signature(text: str) -> bool:
    cues = {ArabicNormalizer.normalize_alef_and_hamza(c) for c in NEGATION_CUES}
    return bool(_tokens(text) & cues)


def cosine(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def semantic_match(student: str, expected: str) -> Tuple[bool, float]:
    """Returns (accepted, similarity). Never raises; on any problem returns (False, 0.0)."""
    if not settings.SEMANTIC_MATCH_ENABLED or not embedding_service.is_real:
        return False, 0.0
    if not student or not expected:
        return False, 0.0
    if negation_signature(student) != negation_signature(expected):
        return False, 0.0
    try:
        sv = embedding_service.embed_text(student, task_type="SEMANTIC_SIMILARITY")
        ev = embedding_service.embed_text(expected, task_type="SEMANTIC_SIMILARITY")
        sim = cosine(sv, ev)
    except Exception as e:
        logger.warning(f"Semantic match failed, keeping string result: {e}")
        return False, 0.0
    return sim >= settings.SEMANTIC_MATCH_THRESHOLD, round(sim, 4)
