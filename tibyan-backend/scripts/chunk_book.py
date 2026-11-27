#!/usr/bin/env python3
"""Split a book text file into page-aware chunks (JSONL). It NEVER invents content.

Input format (prepared by the team from the real book):
    ## اسم الباب            <- starts a chapter (applies to following text)
    [[PAGE 12]]              <- everything after belongs to page 12 (until next marker)
    text paragraphs...

Usage:
    python scripts/chunk_book.py book.txt --document-id <UUID> --madhhab hanbali \
        --source-status VERIFIED_CORPUS --out chunks.jsonl [--volume 1] [--max-chars 900]
Each output line matches the body of POST /api/v1/admin/chunks.
"""
import argparse
import json
import re
import sys

PAGE_RE = re.compile(r"^\[\[PAGE\s+(\d+)\]\]\s*$")


def chunk_text(text: str, max_chars: int = 900, volume: int = 1):
    chapter, page = "غير محدد", None
    buf, buf_page, buf_chapter = [], None, chapter
    out = []

    def flush():
        nonlocal buf
        body = "\n".join(buf).strip()
        if body and buf_page is not None:
            out.append({"chapter": buf_chapter, "volume": volume, "page_number": buf_page, "content": body})
        buf = []

    for raw in text.splitlines():
        line = raw.strip()
        m = PAGE_RE.match(line)
        if m:
            flush()
            page = int(m.group(1))
            continue
        if line.startswith("## "):
            flush()
            chapter = line[3:].strip()
            continue
        if not line:
            continue
        if page is None:
            raise ValueError("Text found before the first [[PAGE n]] marker; every chunk needs a real page number.")
        if not buf:
            buf_page, buf_chapter = page, chapter
        if sum(len(b) for b in buf) + len(line) > max_chars and buf:
            flush()
            buf_page, buf_chapter = page, chapter
        buf.append(line)
    flush()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--document-id", required=True)
    ap.add_argument("--madhhab", required=True, choices=["hanbali", "shafii", "hanafi", "maliki"])
    ap.add_argument("--source-status", default="DEMO_DATA", choices=["VERIFIED_CORPUS", "DEMO_DATA", "SOURCE_UNAVAILABLE"])
    ap.add_argument("--volume", type=int, default=1)
    ap.add_argument("--max-chars", type=int, default=900)
    ap.add_argument("--out", default="-")
    a = ap.parse_args()
    chunks = chunk_text(open(a.file, encoding="utf-8").read(), a.max_chars, a.volume)
    sink = sys.stdout if a.out == "-" else open(a.out, "w", encoding="utf-8")
    for c in chunks:
        sink.write(json.dumps({"document_id": a.document_id, "madhhab": a.madhhab,
                               "source_status": a.source_status, **c}, ensure_ascii=False) + "\n")
    print(f"{len(chunks)} chunks", file=sys.stderr)


if __name__ == "__main__":
    main()
