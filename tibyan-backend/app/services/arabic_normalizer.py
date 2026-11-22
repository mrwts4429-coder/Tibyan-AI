import re
from typing import List, Optional

class ArabicNormalizer:
    @staticmethod
    def clean_tashkeel_and_tatweel(text: str) -> str:
        """Remove Arabic diacritics (harakat/shadda) and tatweel (kashida)."""
        if not text:
            return ""
        # Remove harakat, tanween, sukun, shadda, dagger alef
        text = re.sub(r'[\u064B-\u0652\u0670]', '', text)
        # Remove kashida / tatweel
        text = re.sub(r'\u0640', '', text)
        return text

    @staticmethod
    def normalize_alef_and_hamza(text: str) -> str:
        """Normalize varied alef and hamza forms to standard alef."""
        text = re.sub(r'[إأآا]', 'ا', text)
        text = re.sub(r'ئ', 'ي', text)
        text = re.sub(r'ؤ', 'و', text)
        return text

    @classmethod
    def normalize_for_comparison(cls, text: str, preserve_marbuta: bool = True) -> str:
        """
        Carefully normalize Arabic text for jurisprudence term matching.
        Preserves ة vs ه in sensitive canonical terms unless specifically requested.
        """
        text = cls.clean_tashkeel_and_tatweel(text)
        text = cls.normalize_alef_and_hamza(text)
        # Strip leading definition article (الـ) for flexible matching if term is multi-word
        text = re.sub(r'^\s*ال', '', text)
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        if not preserve_marbuta:
            text = re.sub(r'ة\b', 'ه', text)

        return text

    @classmethod
    def match_fiqh_answer(
        cls,
        student_answer: str,
        expected_answer: str,
        synonyms: Optional[List[str]] = None
    ) -> bool:
        """
        Multi-tier match:
        1. Exact normalized match with ة / ه distinction preserved.
        2. Known accepted Fiqh synonyms match.
        3. Permissive ة / ه match for generic terms.
        """
        if not student_answer or not expected_answer:
            return False

        norm_student = cls.normalize_for_comparison(student_answer, preserve_marbuta=True)
        norm_expected = cls.normalize_for_comparison(expected_answer, preserve_marbuta=True)

        if norm_student == norm_expected:
            return True

        # Check synonyms
        if synonyms:
            for syn in synonyms:
                if norm_student == cls.normalize_for_comparison(syn, preserve_marbuta=True):
                    return True

        # Fallback permissive match on ta-marbuta / haa
        if cls.normalize_for_comparison(student_answer, preserve_marbuta=False) == \
           cls.normalize_for_comparison(expected_answer, preserve_marbuta=False):
            return True

        # Substring containment check for compound answers (e.g., student typed "العقل" for "العقل والتمييز")
        if len(norm_student) >= 4 and norm_student in norm_expected:
            return True

        return False
