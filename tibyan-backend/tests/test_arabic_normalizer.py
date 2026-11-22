from app.services.arabic_normalizer import ArabicNormalizer

def test_clean_tashkeel_and_tatweel():
    raw = "الصَّلَاةُ شـــرْطٌ"
    cleaned = ArabicNormalizer.clean_tashkeel_and_tatweel(raw)
    assert cleaned == "الصلاة شرط"

def test_normalize_alef():
    assert ArabicNormalizer.normalize_alef_and_hamza("إسلام") == "اسلام"
    assert ArabicNormalizer.normalize_alef_and_hamza("أحمد") == "احمد"
    assert ArabicNormalizer.normalize_alef_and_hamza("آدم") == "ادم"

def test_preserve_sensitive_marbuta_vs_haa():
    # In religious terms, "فقه" is fundamentally distinct from "فقة"
    norm_fiqh = ArabicNormalizer.normalize_for_comparison("فقه", preserve_marbuta=True)
    norm_incorrect = ArabicNormalizer.normalize_for_comparison("فقة", preserve_marbuta=True)
    assert norm_fiqh != norm_incorrect

    # In canonical terms, "وجه" is distinct from "وجة"
    assert ArabicNormalizer.normalize_for_comparison("وجه", preserve_marbuta=True) != \
           ArabicNormalizer.normalize_for_comparison("وجة", preserve_marbuta=True)

def test_match_fiqh_answer():
    # Matching with tashkeel and alef differences
    assert ArabicNormalizer.match_fiqh_answer(
        student_answer="طهارة الحدث",
        expected_answer="طَهَارَةُ الْحَدَثِ"
    ) is True

    # Matching with synonyms
    assert ArabicNormalizer.match_fiqh_answer(
        student_answer="الوضوء والغسل",
        expected_answer="رفع الحدث الأصغر والأكبر",
        synonyms=["الوضوء والغسل", "الطهارة المائية"]
    ) is True

    # Non-matching
    assert ArabicNormalizer.match_fiqh_answer(
        student_answer="الصيام",
        expected_answer="طهارة الحدث"
    ) is False
