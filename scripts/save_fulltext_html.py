#!/usr/bin/env python3
"""Save article HTML with local rendering assets and extracted reading text."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/149.0.0.0 Safari/537.36"
)

IMAGE_ATTRS = (
    "src",
    "data-src",
    "data-original",
    "data-lazy-src",
    "data-actualsrc",
)
SRCSET_ATTRS = ("srcset", "data-srcset")
ASSET_EXTENSIONS = {
    ".apng",
    ".avif",
    ".css",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    ".webp",
}


class AssetCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: set[str] = set()
        self.text_parts: list[str] = []
        self.title_parts: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {name.lower(): value or "" for name, value in attrs}
        tag = tag.lower()
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag in {"img", "image"}:
            for attr in IMAGE_ATTRS:
                self._add_url(attr_map.get(attr, ""))
            for attr in SRCSET_ATTRS:
                self._add_srcset(attr_map.get(attr, ""))
        elif tag == "source":
            for attr in SRCSET_ATTRS:
                self._add_srcset(attr_map.get(attr, ""))
            for attr in IMAGE_ATTRS:
                self._add_url(attr_map.get(attr, ""))
        elif tag == "link" and "stylesheet" in attr_map.get("rel", "").lower():
            self._add_url(attr_map.get("href", ""))
        elif tag == "a":
            href = attr_map.get("href", "")
            if looks_like_asset(href):
                self._add_url(href)
        style = attr_map.get("style", "")
        for match in re.finditer(r"url\(([^)]+)\)", style):
            self._add_url(match.group(1).strip(" \t\r\n'\""))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "noscript"} and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag in {"p", "div", "section", "article", "br", "h1", "h2", "h3", "li"}:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        stripped = " ".join(data.split())
        if not stripped:
            return
        if self._in_title:
            self.title_parts.append(stripped)
        self.text_parts.append(stripped + " ")

    def _add_url(self, value: str) -> None:
        value = html.unescape(value.strip())
        if value and is_fetchable_asset(value):
            self.urls.add(value)

    def _add_srcset(self, value: str) -> None:
        for url, _descriptor in parse_srcset(value):
            self._add_url(url)

    @property
    def text(self) -> str:
        raw = "".join(self.text_parts)
        lines = [" ".join(line.split()) for line in raw.splitlines()]
        return "\n".join(line for line in lines if line).strip()

    @property
    def title(self) -> str:
        return " ".join(self.title_parts).strip()


def is_fetchable_asset(value: str) -> bool:
    if not value:
        return False
    lowered = value.lower()
    return not lowered.startswith(
        ("data:", "blob:", "javascript:", "mailto:", "tel:", "#", "about:")
    )


def looks_like_asset(value: str) -> bool:
    if not is_fetchable_asset(value):
        return False
    path = urllib.parse.urlparse(html.unescape(value)).path.lower()
    return any(path.endswith(ext) for ext in ASSET_EXTENSIONS if ext != ".css")


def parse_srcset(value: str) -> list[tuple[str, str]]:
    parts: list[tuple[str, str]] = []
    for chunk in html.unescape(value or "").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        fields = chunk.split()
        if fields:
            parts.append((fields[0], " ".join(fields[1:])))
    return parts


def request_bytes(url: str, referer: str = "") -> tuple[bytes, str, str]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme == "file":
        local_path = Path(urllib.request.url2pathname(parsed.path))
        data = local_path.read_bytes()
        content_type = mimetypes.guess_type(local_path.name)[0] or "application/octet-stream"
        return data, content_type, local_path.resolve().as_uri()
    if not parsed.scheme and Path(url).exists():
        local_path = Path(url)
        data = local_path.read_bytes()
        content_type = mimetypes.guess_type(local_path.name)[0] or "application/octet-stream"
        return data, content_type, local_path.resolve().as_uri()

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,image/avif,image/webp,image/png,image/svg+xml,image/*,*/*;q=0.8",
    }
    if referer:
        headers["Referer"] = referer
    cookie = os.environ.get("HTML_COOKIE", "").strip()
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
        return data, resp.headers.get("content-type", ""), resp.geturl()


def read_html(args: argparse.Namespace) -> tuple[str, str]:
    if args.html_file:
        html_path = Path(args.html_file).resolve()
        base_url = args.base_url or html_path.as_uri()
        if args.base_url and not urllib.parse.urlparse(args.base_url).scheme and Path(args.base_url).exists():
            base_url = Path(args.base_url).resolve().as_uri()
        return html_path.read_text(encoding="utf-8"), base_url
    data, content_type, final_url = request_bytes(args.url)
    charset = "utf-8"
    match = re.search(r"charset=([\w.-]+)", content_type, re.I)
    if match:
        charset = match.group(1)
    return data.decode(charset, errors="replace"), final_url


def local_name_for(url: str, content_type: str, used: set[str]) -> str:
    parsed = urllib.parse.urlparse(url)
    base = Path(urllib.parse.unquote(parsed.path)).name
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    if not base:
        base = "asset"
    stem = Path(base).stem or "asset"
    suffix = Path(base).suffix.lower()
    if not suffix or len(suffix) > 8:
        guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
        suffix = guessed or ".bin"
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    candidate = f"{stem}_{digest}{suffix}"
    while candidate in used:
        digest = hashlib.sha1((url + candidate).encode("utf-8")).hexdigest()[:10]
        candidate = f"{stem}_{digest}{suffix}"
    used.add(candidate)
    return candidate


def save_assets(
    urls: set[str],
    base_url: str,
    asset_dir: Path,
    html_out_dir: Path,
) -> tuple[dict[str, str], list[str]]:
    rewrites: dict[str, str] = {}
    failures: list[str] = []
    used_names: set[str] = set()
    asset_dir.mkdir(parents=True, exist_ok=True)
    for raw_url in sorted(urls):
        absolute = urllib.parse.urljoin(base_url, raw_url)
        try:
            data, content_type, final_url = request_bytes(absolute, referer=base_url)
        except (ValueError, urllib.error.URLError, TimeoutError, OSError) as exc:
            failures.append(f"{absolute} :: {exc}")
            continue
        final_url = final_url or absolute
        filename = local_name_for(final_url, content_type, used_names)
        out = asset_dir / filename
        out.write_bytes(data)
        rel = Path(os.path.relpath(out, html_out_dir)).as_posix()
        rewrites[raw_url] = rel
        rewrites[html.escape(raw_url, quote=True)] = rel
        rewrites[absolute] = rel
        rewrites[html.escape(absolute, quote=True)] = rel
    return rewrites, failures


def rewrite_srcsets(markup: str, rewrites: dict[str, str]) -> str:
    def replace_srcset(match: re.Match[str]) -> str:
        quote = match.group(1)
        value = html.unescape(match.group(2))
        rewritten = []
        changed = False
        for url, descriptor in parse_srcset(value):
            local = rewrites.get(url)
            if local:
                changed = True
                rewritten.append(" ".join(x for x in (local, descriptor) if x))
            else:
                rewritten.append(" ".join(x for x in (url, descriptor) if x))
        if not changed:
            return match.group(0)
        return f"srcset={quote}{html.escape(', '.join(rewritten), quote=True)}{quote}"

    return re.sub(r"srcset\s*=\s*(['\"])(.*?)\1", replace_srcset, markup, flags=re.I | re.S)


def rewrite_html(markup: str, rewrites: dict[str, str]) -> str:
    rewritten = rewrite_srcsets(markup, rewrites)
    for original, local in sorted(rewrites.items(), key=lambda item: len(item[0]), reverse=True):
        rewritten = rewritten.replace(original, local)
    return rewritten


def write_text_file(
    text_out: Path,
    title: str,
    url: str,
    access_route: str,
    body: str,
) -> None:
    acquired = dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")
    header = [
        f"Title: {title or 'Unknown'}",
        f"URL: {url or 'Unknown'}",
        f"Access route: {access_route or 'Unknown'}",
        f"Acquired: {acquired}",
        "",
    ]
    text_out.parent.mkdir(parents=True, exist_ok=True)
    text_out.write_text("\n".join(header) + body.strip() + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--url", help="Article HTML URL to download.")
    source.add_argument("--html-file", help="Browser-captured HTML snapshot to localize.")
    parser.add_argument("--base-url", help="Base URL for a captured HTML snapshot.")
    parser.add_argument("--out-html", required=True)
    parser.add_argument("--asset-dir", help="Defaults to <out-html stem>_assets next to out-html.")
    parser.add_argument("--text-out", help="Defaults to <out-html stem>.txt next to out-html.")
    parser.add_argument("--title", default="")
    parser.add_argument("--access-route", default="")
    parser.add_argument("--min-text-bytes", type=int, default=2000)
    args = parser.parse_args()

    markup, base_url = read_html(args)
    collector = AssetCollector()
    collector.feed(markup)

    out_html = Path(args.out_html)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    asset_dir = Path(args.asset_dir) if args.asset_dir else out_html.with_name(f"{out_html.stem}_assets")
    text_out = Path(args.text_out) if args.text_out else out_html.with_suffix(".txt")

    rewrites, failures = save_assets(collector.urls, base_url, asset_dir, out_html.parent)
    rewritten = rewrite_html(markup, rewrites)
    out_html.write_text(rewritten, encoding="utf-8")

    title = args.title or collector.title
    body = collector.text
    write_text_file(text_out, title, base_url or args.url or args.base_url or "", args.access_route, body)

    if len(body.encode("utf-8")) < args.min_text_bytes:
        print(
            f"warning: extracted text is short ({len(body.encode('utf-8'))} bytes); verify this is full text",
            file=sys.stderr,
        )
    asset_count = len(set(rewrites.values()))
    print(
        f"saved html={out_html} text={text_out} assets={asset_count} failures={len(failures)}"
    )
    if failures:
        failures_file = asset_dir / "asset_failures.txt"
        failures_file.write_text("\n".join(failures) + "\n", encoding="utf-8")
        print(f"asset failures recorded in {failures_file}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
