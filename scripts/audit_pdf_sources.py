#!/usr/bin/env python3
"""Create a metadata-based provenance audit for existing PDF files.

This script does not prove that a PDF came from HKU or an official publisher.
It triages legacy PDFs whose source route was not recorded.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
from pathlib import Path


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def find_doi(text: str) -> str:
    match = re.search(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", text)
    return match.group(0).rstrip(").,;") if match else ""


def pdf_info(path: Path) -> dict[str, str]:
    meta: dict[str, str] = {}
    first_page = ""
    pages = ""
    try:
        import fitz  # type: ignore

        doc = fitz.open(path)
        pages = str(doc.page_count)
        meta = {k: str(v or "") for k, v in (doc.metadata or {}).items()}
        if doc.page_count:
            first_page = doc[0].get_text("text")[:1200]
        doc.close()
    except Exception as exc:
        meta["error"] = str(exc)

    raw = path.read_bytes()
    head = raw[:3_000_000].decode("latin1", errors="ignore")
    urls = sorted(set(re.findall(r"https?://[^\s<>)\"\]]+", head)))[:20]
    dois = sorted(set(re.findall(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", head)))[:20]

    return {
        "pages": pages,
        "title": meta.get("title", ""),
        "creator": meta.get("creator", ""),
        "producer": meta.get("producer", ""),
        "subject": meta.get("subject", ""),
        "first_page": " ".join(first_page.split())[:500],
        "raw_urls": ";".join(urls),
        "raw_dois": ";".join(doi.rstrip(").,;") for doi in dois),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": str(len(raw)),
    }


def guess_source(info: dict[str, str], cite_doi: str) -> tuple[str, str]:
    blob = " ".join(
        info.get(key, "")
        for key in ["title", "creator", "producer", "subject", "first_page", "raw_urls", "raw_dois"]
    ).lower()
    if "skia/pdf" in blob or "chromium" in blob or info.get("first_page", "").lower().startswith("page 1/"):
        return "browser-print-or-html-pdf", "redo official/HKU check; replace if official PDF is accessible"
    if "10.21203/" in cite_doi.lower() or "research square" in blob or "physical sciences - article" in blob:
        return "official-preprint-or-preprint-copy", "preprint is not a paid HKUL journal PDF; verify if a journal version exists"
    if "open access" in blob or "creativecommons.org/licenses/by" in blob:
        return "official-open-likely", "confirm source URL and record manifest row"
    if "springer" in blob or "ieee" in blob or "optica" in blob or "cvpr" in blob:
        return "publisher-likely", "confirm official/HKU route and record manifest row"
    return "unknown-legacy", "source route not provable from metadata"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--paper-dir", required=True)
    parser.add_argument("--cite-dir", default="")
    parser.add_argument("--out", required=True)
    parser.add_argument("--keys", nargs="*", default=[])
    args = parser.parse_args()

    paper_dir = Path(args.paper_dir)
    cite_dir = Path(args.cite_dir) if args.cite_dir else None
    keys = set(args.keys)
    pdfs = sorted(paper_dir.glob("*.pdf"))
    if keys:
        pdfs = [path for path in pdfs if path.stem in keys]

    rows: list[dict[str, str]] = []
    for pdf in pdfs:
        key = pdf.stem
        cite_doi = ""
        if cite_dir:
            cite = cite_dir / f"{key}.md"
            if cite.exists():
                cite_doi = find_doi(read_text(cite))
        info = pdf_info(pdf)
        guess, action = guess_source(info, cite_doi)
        rows.append(
            {
                "key": key,
                "pdf": str(pdf),
                "cite_doi": cite_doi,
                "bytes": info["bytes"],
                "pages": info["pages"],
                "sha256": info["sha256"],
                "metadata_title": info["title"],
                "creator": info["creator"],
                "producer": info["producer"],
                "subject": info["subject"],
                "raw_dois": info["raw_dois"],
                "raw_urls": info["raw_urls"],
                "source_guess": guess,
                "required_action": action,
            }
        )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else ["key"]
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out} rows={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
