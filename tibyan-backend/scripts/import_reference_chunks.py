#!/usr/bin/env python3
"""Validate or import the supplied book paragraphs as DEMO_DATA pending review."""
import argparse
import hashlib
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple
from uuid import UUID

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.services.embedding_service import embedding_service


DATA_FILES = ("wudu_all_books.json", "osool_al_osool.json")
DIMENSIONS = 1536
ARABIC_MADHHAB = {
    "حنبلي": "hanbali",
    "شافعي": "shafii",
    "حنفي": "hanafi",
    "مالكي": "maliki",
    "عام": "general",
    "أصول الفقه": "usul_fiqh",
}
BOOK_MADHHABS = {
    "الروض المربع بشرح زاد المستقنع": "hanbali",
    "كفاية الأخيار في حل غاية الاختصار": "shafii",
    "الهداية في شرح بداية المبتدي": "hanafi",
    "الثمر الداني شرح رسالة ابن أبي زيد القيرواني": "maliki",
    "الفقه الميسر في ضوء الكتاب والسنة": "general",
    "الأصول من علم الأصول": "usul_fiqh",
}


def load_records(data_dir: Path) -> List[dict]:
    import json

    records: List[dict] = []
    for filename in DATA_FILES:
        path = data_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Required input file not found: {path}")
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(payload, list):
            raise ValueError(f"{filename} must contain a JSON array")
        for index, row in enumerate(payload, 1):
            if not isinstance(row, dict):
                raise ValueError(f"{filename} row {index} must be a JSON object")
            for field in ("book", "madhhab", "chapter", "page", "text"):
                if field not in row:
                    raise ValueError(f"{filename} row {index} is missing {field}")
            book = str(row["book"]).strip()
            if book not in BOOK_MADHHABS:
                raise ValueError(f"{filename} row {index} has an unknown book: {book}")
            db_madhhab = ARABIC_MADHHAB.get(str(row["madhhab"]).strip())
            if not db_madhhab or db_madhhab != BOOK_MADHHABS[book]:
                raise ValueError(f"{filename} row {index} has a book/madhhab mismatch")
            try:
                page_number = int(row["page"])
            except (TypeError, ValueError):
                raise ValueError(f"{filename} row {index} has an invalid page number")
            content = str(row["text"]).strip()
            if page_number < 1 or not content:
                raise ValueError(f"{filename} row {index} needs a positive page and non-empty text")
            records.append({
                "book": book,
                "madhhab": db_madhhab,
                "chapter": str(row["chapter"]).strip(),
                "section": str(row.get("category") or "").strip() or None,
                "page_number": page_number,
                "content": content,
            })
    return records


def print_counts(title: str, counts: Counter) -> None:
    print(title)
    for book in BOOK_MADHHABS:
        print(f"  {book}: {counts.get(book, 0)}")


def import_records(records: List[dict], uploaded_by: str) -> Tuple[Counter, Counter]:
    from supabase import create_client

    try:
        UUID(uploaded_by)
    except ValueError:
        raise ValueError("--uploaded-by must be a valid Supabase user UUID")

    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be configured")
    if not embedding_service.is_real:
        raise RuntimeError("A real GEMINI_API_KEY is required; fake development embeddings are refused")

    client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
    admin = (
        client.table("student_profiles")
        .select("id,is_admin")
        .eq("id", uploaded_by)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not admin or not admin[0].get("is_admin"):
        raise RuntimeError("--uploaded-by must identify an existing admin user")

    documents = (
        client.table("reference_documents")
        .select("id,title,madhhab")
        .in_("title", list(BOOK_MADHHABS))
        .execute()
        .data
        or []
    )
    documents_by_title = {row["title"]: row for row in documents}
    missing = [title for title in BOOK_MADHHABS if title not in documents_by_title]
    if missing:
        raise RuntimeError(
            "Reference documents are missing; apply the two SQL migration files first: "
            + ", ".join(missing)
        )
    for title, expected_madhhab in BOOK_MADHHABS.items():
        if documents_by_title[title]["madhhab"] != expected_madhhab:
            raise RuntimeError(f"Database madhhab does not match the import mapping for: {title}")

    document_ids = [row["id"] for row in documents]
    existing = (
        client.table("reference_chunks")
        .select("document_id,page_number,content_hash")
        .in_("document_id", document_ids)
        .execute()
        .data
        or []
    )
    known = {
        (row["document_id"], row["page_number"], row["content_hash"])
        for row in existing
    }

    inserted = Counter()
    skipped = Counter()
    batch = []
    batch_books = []

    def flush_batch() -> None:
        nonlocal batch, batch_books
        if batch:
            client.table("reference_chunks").insert(batch).execute()
            inserted.update(batch_books)
            batch = []
            batch_books = []

    for record in records:
        document_id = documents_by_title[record["book"]]["id"]
        content_hash = hashlib.md5(record["content"].encode("utf-8")).hexdigest()
        signature = (document_id, record["page_number"], content_hash)
        if signature in known:
            skipped[record["book"]] += 1
            continue

        vector = embedding_service.embed_text(
            record["content"],
            task_type="RETRIEVAL_DOCUMENT",
        )
        if len(vector) != DIMENSIONS:
            raise RuntimeError(
                f"Embedding dimension mismatch for {record['book']} page {record['page_number']}"
            )
        batch.append({
            "document_id": document_id,
            "madhhab": record["madhhab"],
            "chapter": record["chapter"],
            "section": record["section"],
            "volume": 1,
            "page_number": record["page_number"],
            "content": record["content"],
            "embedding": vector,
            "source_status": "DEMO_DATA",
            "uploaded_by": uploaded_by,
        })
        batch_books.append(record["book"])
        known.add(signature)
        if len(batch) >= 10:
            flush_batch()

    flush_batch()
    return inserted, skipped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=BACKEND_DIR / "data")
    parser.add_argument("--upload", action="store_true", help="Generate real embeddings and insert DEMO_DATA rows")
    parser.add_argument("--uploaded-by", help="UUID of the admin responsible for importing these chunks")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        records = load_records(args.data_dir)
        counts = Counter(row["book"] for row in records)
        print_counts(f"Validated {len(records)} paragraphs:", counts)

        if not args.upload:
            print("Validation only; no database rows were written.")
            return 0
        if not args.uploaded_by:
            parser.error("--uploaded-by is required with --upload")

        inserted, skipped = import_records(records, args.uploaded_by)
        print_counts("Inserted as DEMO_DATA (awaiting independent review):", inserted)
        print_counts("Skipped as existing duplicates:", skipped)
        print(f"Inserted {sum(inserted.values())}; skipped {sum(skipped.values())}.")
        return 0
    except Exception as exc:
        print(f"Import stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
