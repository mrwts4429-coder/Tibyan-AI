"""AI-written explanation of WHY a wrongly chosen rule does not apply (Mini Deduction Lab).

Safety design (this is religious content, so the model must never add its own rulings):
- The model only RE-PHRASES the stored, already-authored explanation. It gets no permission
  to add rulings, evidences, books, or page numbers.
- Output is validated; anything suspicious falls back to the static stored explanation.
- Any failure (no key, network error, empty/long output, new numbers) -> static text.
"""
import logging
import re
from typing import Optional, Tuple
from app.core.config import settings

logger = logging.getLogger(__name__)

MAX_LEN = 500

SYSTEM_INSTRUCTION = """أنت مساعد تعليمي في منصة 'تبيان AI' لطلاب العلوم الشرعية.
مهمتك فقط: إعادة صياغة التفسير المعتمد المرفق ليشرح للطالب بلغة عربية واضحة وموجزة لماذا الخيار الذي اختاره لا ينطبق على المسألة.
قواعد صارمة:
1. استخدم المعلومات الواردة في (التفسير المعتمد) فقط، ولا تضف أي حكم أو قاعدة أو تعليل من عندك.
2. ممنوع ذكر أي آية أو حديث أو اسم كتاب أو رقم صفحة أو قول عالم لم يرد في النص المرفق.
3. لا تصدر فتوى ولا تعمّم الحكم على مسائل أخرى.
4. اكتب فقرة واحدة قصيرة (لا تزيد على ثلاث جمل) دون عناوين أو قوائم.
5. إن لم يكفِ التفسير المعتمد لشرح السبب، كرر معناه كما هو دون إضافة."""


def _digits(text: str) -> set:
    # Arabic-Indic and ASCII digits -> normalized set of numbers present
    t = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    return set(re.findall(r"\d+", t))


def is_safe_output(candidate: str, source_texts: str) -> bool:
    """Reject empty/long text and any number (page, hadith no., ayah no.) not present in the inputs."""
    if not candidate or not candidate.strip():
        return False
    if len(candidate) > MAX_LEN:
        return False
    if not _digits(candidate) <= _digits(source_texts):
        return False
    if re.search(r"[\[\]{}<>#*`]", candidate):  # no markup / lists
        return False
    return True


class AIFeedbackService:
    def __init__(self):
        self.client = None
        if settings.GEMINI_API_KEY:
            try:
                from google import genai
                self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
            except Exception as e:
                logger.warning(f"AI feedback client init failed: {e}")

    def explain_wrong_option(
        self,
        question_text: str,
        selected_text: str,
        correct_text: str,
        grounded_explanation: str,
    ) -> Tuple[str, str]:
        """Returns (explanation, source) where source is "AI" or "STATIC"."""
        if not self.client:
            return grounded_explanation, "STATIC"
        try:
            from google.genai import types
            prompt = (
                f"السؤال: {question_text}\n"
                f"الخيار الذي اختاره الطالب (وهو خاطئ): {selected_text}\n"
                f"الخيار الصحيح: {correct_text}\n"
                f"التفسير المعتمد: {grounded_explanation}"
            )
            response = self.client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.2,
                    max_output_tokens=400,
                ),
            )
            text = (getattr(response, "text", None) or "").strip()
            if is_safe_output(text, prompt):
                return text, "AI"
            logger.warning("AI feedback rejected by safety check; using static explanation.")
        except Exception as e:
            logger.warning(f"AI feedback failed, using static explanation: {e}")
        return grounded_explanation, "STATIC"


ai_feedback_service = AIFeedbackService()
