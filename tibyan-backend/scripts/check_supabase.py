from pathlib import Path
import sys

from supabase import create_client


REQUIRED_TABLES = (
    "student_profiles",
    "reference_documents",
    "reference_chunks",
    "knowledge_trees",
    "quiz_sessions",
    "quiz_session_questions",
    "quiz_attempts",
    "student_mistakes",
    "student_progress",
)
TABLE_PROBE_COLUMNS = {
    "student_progress": "user_id",
}


def static_schema_checks(schema_path: Path) -> list[str]:
    errors: list[str] = []
    if not schema_path.exists():
        return [f"ملف المخطط غير موجود: {schema_path}"]

    schema = schema_path.read_text(encoding="utf-8")

    for table in REQUIRED_TABLES:
        if f"CREATE TABLE IF NOT EXISTS public.{table}" not in schema:
            errors.append(f"جدول مفقود من schema.sql: {table}")

    hnsw = (
        "CREATE INDEX IF NOT EXISTS idx_chunks_embedding_hnsw "
        "ON public.reference_chunks USING hnsw (embedding vector_cosine_ops)"
    )
    if hnsw not in schema:
        errors.append("فهرس HNSW لعمود embedding غير موجود")
    if "EMBEDDING VECTOR(1536)" not in schema.upper():
        errors.append("عمود embedding ليس VECTOR(1536)")

    if "CREATE OR REPLACE FUNCTION public.match_reference_chunks(" not in schema:
        errors.append("دالة match_reference_chunks غير موجودة")
    if "GRANT EXECUTE ON FUNCTION public.match_reference_chunks(vector, float, int, madhhab_enum) TO service_role" not in schema:
        errors.append("دالة البحث ليست مقيدة لخدمة service_role")

    for table in REQUIRED_TABLES:
        rls = f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY"
        if rls not in schema:
            errors.append(f"RLS غير مفعل لجدول: {table}")

    secret_block = (
        "REVOKE ALL ON public.quiz_session_questions FROM anon, authenticated"
        in schema
        and "ALTER TABLE public.quiz_session_questions ENABLE ROW LEVEL SECURITY"
        in schema
        and "quiz_session_questions has RLS enabled with ZERO policies"
        in schema
    )
    if not secret_block:
        errors.append("حماية quiz_session_questions غير مكتملة")

    return errors


def live_supabase_checks(url: str, service_role_key: str) -> list[str]:
    errors: list[str] = []

    if not url or not service_role_key:
        return ["بيانات الاتصال غير مفعلة: ضع SUPABASE_URL وSUPABASE_SERVICE_ROLE_KEY في tibyan-backend/.env"]

    if "your_supabase" in url.lower() or "your_supabase" in service_role_key.lower():
        return ["بيانات الاتصال ما زالت قيماً تجريبية"]

    if not url.startswith("https://"):
        return ["SUPABASE_URL يجب أن يبدأ بـ https:// ويكون رابط مشروع Supabase API"]

    try:
        client = create_client(url, service_role_key)
    except Exception as exc:
        return [f"تعذر إنشاء عميل Supabase: {exc.__class__.__name__}"]

    for table in REQUIRED_TABLES:
        try:
            column = TABLE_PROBE_COLUMNS.get(table, "id")
            client.table(table).select(column).limit(1).execute()
            print(f"[PASS] جدول موجود ويمكن الوصول إليه: {table}")
        except Exception as exc:
            errors.append(f"تعذر الوصول إلى جدول {table}: {exc}")

    try:
        books = (
            client.table("reference_documents")
            .select("title, author, madhhab, source_status")
            .limit(10)
            .execute()
        )
        rows = books.data or []
        if rows:
            print(f"[PASS] الكتب المرجعية الظاهرة: {len(rows)}")
            for book in rows:
                print(
                    f"  - {book.get('title', 'بدون عنوان')} — "
                    f"{book.get('author', 'مؤلف غير محدد')} "
                    f"({book.get('madhhab', 'غير محدد')}, "
                    f"{book.get('source_status', 'غير محدد')})"
                )
        else:
            print("[WARN] جدول الكتب متاح، لكنه لا يحتوي سجلات حالياً")
    except Exception as exc:
        errors.append(f"تعذر قراءة الكتب المرجعية: {exc}")

    try:
        zero_vector = [0.0] * 1536
        client.rpc(
            "match_reference_chunks",
            {
                "query_embedding": zero_vector,
                "match_threshold": 1.1,
                "match_count": 1,
                "filter_madhhab": "hanbali",
            },
        ).execute()
        print("[PASS] دالة match_reference_chunks تعمل")
    except Exception as exc:
        errors.append(f"تعذر تنفيذ match_reference_chunks: {exc}")

    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    backend_dir = Path(__file__).resolve().parents[1]
    project_dir = backend_dir.parent
    sys.path.insert(0, str(backend_dir))

    from app.core.config import settings

    schema_path = project_dir / "supabase" / "schema.sql"
    print("فحص schema.sql...")
    static_errors = static_schema_checks(schema_path)

    if static_errors:
        for error in static_errors:
            print(f"[FAIL] {error}")
    else:
        print("[PASS] المخطط يحتوي الجداول التسعة وفهرس HNSW 1536 ودالة البحث وRLS")

    print("\nفحص الاتصال الفعلي...")
    live_errors = live_supabase_checks(
        settings.SUPABASE_URL,
        settings.SUPABASE_SERVICE_ROLE_KEY,
    )

    for error in live_errors:
        print(f"[FAIL] {error}")

    if static_errors or live_errors:
        return 1

    print("\n[PASS] فحص Supabase اكتمل بنجاح")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
