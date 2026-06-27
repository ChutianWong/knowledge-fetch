#!/usr/bin/env python3
"""Save a Google Scholar BibTeX entry as <bibkey>.md."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def parse_key(bibtex: str) -> str:
    match = re.search(r"@\w+\s*\{\s*([^,\s]+)", bibtex)
    if not match:
        raise SystemExit("Could not find BibTeX key.")
    key = match.group(1).strip()
    key = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", key)
    key = key.strip(" .")
    if not key:
        raise SystemExit("BibTeX key is empty after sanitizing.")
    return key


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cite-dir", required=True, help="Destination cite directory.")
    parser.add_argument("--bibtex-file", help="BibTeX input file. Reads stdin when omitted.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing note.")
    args = parser.parse_args()

    if args.bibtex_file:
        bibtex = Path(args.bibtex_file).read_text(encoding="utf-8").strip()
    else:
        bibtex = sys.stdin.read().strip()

    if not bibtex:
        raise SystemExit("Empty BibTeX input.")

    key = parse_key(bibtex)
    cite_dir = Path(args.cite_dir)
    cite_dir.mkdir(parents=True, exist_ok=True)
    out = cite_dir / f"{key}.md"

    if out.exists() and not args.overwrite:
        raise SystemExit(f"Refusing to overwrite existing file: {out}")

    out.write_text(bibtex.rstrip() + "\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
