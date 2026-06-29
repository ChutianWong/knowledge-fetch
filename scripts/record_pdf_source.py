#!/usr/bin/env python3
"""Upsert a PDF provenance row into paper_source_manifest.tsv."""

from __future__ import annotations

import argparse
import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path


COLUMNS = [
    "key",
    "doi",
    "publisher",
    "source_class",
    "source_url",
    "access_route",
    "hku_preflight",
    "pdf_sha256",
    "bytes",
    "status",
    "checked_at",
    "notes",
]

SOURCE_CLASSES = {
    "official-open-pdf",
    "official-open-print",
    "hku-eproxy-pdf",
    "hku-eproxy-print",
    "google-fallback-pdf",
    "official-preprint",
    "unknown-legacy",
    "unavailable",
}

HKU_PREFLIGHT = {
    "not-needed-open",
    "passed-visible-browser",
    "login-needed-user-stopped",
    "failed-visible-browser",
    "not-done",
}


def pdf_hash_and_size(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    return hashlib.sha256(raw).hexdigest(), str(len(raw))


def validate_pdf(path: Path) -> None:
    if not path.exists():
        raise SystemExit(f"PDF does not exist: {path}")
    with path.open("rb") as handle:
        sig = handle.read(5)
    if sig != b"%PDF-":
        raise SystemExit(f"Not a PDF header: {path}")


def read_manifest(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        missing = [col for col in COLUMNS if col not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"Manifest missing required columns: {', '.join(missing)}")
        return [{col: row.get(col, "") for col in COLUMNS} for row in reader]


def write_manifest(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--doi", default="")
    parser.add_argument("--publisher", default="")
    parser.add_argument("--source-class", required=True, choices=sorted(SOURCE_CLASSES))
    parser.add_argument("--source-url", default="")
    parser.add_argument("--access-route", default="")
    parser.add_argument("--hku-preflight", required=True, choices=sorted(HKU_PREFLIGHT))
    parser.add_argument("--pdf", default="", help="Validated PDF path; optional for unavailable records.")
    parser.add_argument("--status", required=True)
    parser.add_argument("--checked-at", default="")
    parser.add_argument("--notes", default="")
    args = parser.parse_args()

    sha256 = ""
    bytes_value = ""
    if args.pdf:
        pdf = Path(args.pdf)
        validate_pdf(pdf)
        sha256, bytes_value = pdf_hash_and_size(pdf)

    checked_at = args.checked_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    new_row = {
        "key": args.key,
        "doi": args.doi,
        "publisher": args.publisher,
        "source_class": args.source_class,
        "source_url": args.source_url,
        "access_route": args.access_route,
        "hku_preflight": args.hku_preflight,
        "pdf_sha256": sha256,
        "bytes": bytes_value,
        "status": args.status,
        "checked_at": checked_at,
        "notes": args.notes,
    }

    manifest = Path(args.manifest)
    rows = read_manifest(manifest)
    replaced = False
    for index, row in enumerate(rows):
        if row["key"] == args.key:
            rows[index] = new_row
            replaced = True
            break
    if not replaced:
        rows.append(new_row)

    rows.sort(key=lambda row: row["key"].lower())
    write_manifest(manifest, rows)
    action = "updated" if replaced else "added"
    print(f"{action} {args.key} in {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
