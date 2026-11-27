import sys, pathlib
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from chunk_book import chunk_text

SAMPLE = "## باب أ\n[[PAGE 5]]\nفقرة أولى\nفقرة ثانية\n[[PAGE 6]]\nفقرة ثالثة\n## باب ب\n[[PAGE 7]]\nفقرة رابعة\n"


def test_pages_and_chapters_preserved():
    out = chunk_text(SAMPLE, max_chars=1000)
    assert [(c["chapter"], c["page_number"]) for c in out] == [("باب أ", 5), ("باب أ", 6), ("باب ب", 7)]
    assert out[0]["content"] == "فقرة أولى\nفقرة ثانية"


def test_splits_long_pages_keeping_page_number():
    out = chunk_text("[[PAGE 9]]\n" + "\n".join(["س" * 40] * 5), max_chars=100)
    assert len(out) > 1 and all(c["page_number"] == 9 for c in out)


def test_text_before_first_page_marker_rejected():
    with pytest.raises(ValueError):
        chunk_text("نص بلا رقم صفحة")
