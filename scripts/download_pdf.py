#!/usr/bin/env python3
"""Download a URL as a PDF only when the response is a real PDF."""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import urllib.request
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--referer", default="")
    parser.add_argument("--min-bytes", type=int, default=10000)
    args = parser.parse_args()

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/149.0.0.0 Safari/537.36"
        ),
        "Accept": "application/pdf,application/octet-stream,text/html;q=0.9,*/*;q=0.8",
    }
    if args.referer:
        headers["Referer"] = args.referer
    cookie = os.environ.get("PDF_COOKIE", "").strip()
    if cookie:
        headers["Cookie"] = cookie

    req = urllib.request.Request(args.url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
            status = getattr(resp, "status", None)
            content_type = resp.headers.get("content-type", "")
            final_url = resp.geturl()
    except Exception as exc:
        print(f"download failed: {exc}", file=sys.stderr)
        return 2

    sig = data[:5].decode("ascii", errors="replace")
    if sig != "%PDF-" or len(data) < args.min_bytes:
        print(
            f"not a valid PDF: status={status} content_type={content_type!r} "
            f"bytes={len(data)} sig={sig!r} final_url={final_url}",
            file=sys.stderr,
        )
        return 3

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    sha256 = hashlib.sha256(data).hexdigest()
    print(
        f"saved {out} bytes={len(data)} sha256={sha256} "
        f"status={status} content_type={content_type!r} final_url={final_url}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
