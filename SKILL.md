---
name: knowledge-fetch
description: Fetch references into a local knowledge base. Use when Codex needs to save BibTeX entries under a cite folder, save PDFs under a paper folder, prefer official publisher PDFs, check HKU eproxy login in a visible browser before subscribed publisher access, record PDF provenance, audit or replace legacy/fallback PDFs, refresh derived extraction caches after replacement, print readable full-text pages to PDF, and fall back to high-confidence first-page Google PDF results.
---

# Knowledge Fetch

Use this skill to build a local paper knowledge base from references.

Configure a knowledge root before running examples:

```powershell
$env:KNOWLEDGE_ROOT = "<absolute path to your knowledge folder>"
```

The folder layout is:

- BibTeX notes: `$env:KNOWLEDGE_ROOT/cite`
- Papers: `$env:KNOWLEDGE_ROOT/paper`
- Provenance manifest: `$env:KNOWLEDGE_ROOT/paper_source_manifest.tsv`

Limit publisher-site access to individual references or small user-approved batches.

## Core Rules

1. Save the BibTeX note first.
2. Use the BibTeX key as the filename stem for citation and paper files.
3. Use official open access first.
4. Check HKU eproxy login in a visible browser before closed official publisher downloads.
5. Use HKU eproxy for closed official publisher pages when the user has authorized HKU access.
6. Use first-page Google Search PDF results only after official access and HKU eproxy fail.
7. Upgrade an existing fallback PDF to an official or HKU PDF when that source becomes accessible.
8. Print a readable full-text article page to PDF when no downloadable PDF is available.
9. Verify saved PDF files by checking the `%PDF-` header, plausible file size, first-page text, DOI/title, and SHA256.
10. Record the source route for every saved PDF in `paper_source_manifest.tsv`.
11. Treat any legacy PDF with no manifest row as `unknown-legacy` until audited.
12. When replacing a PDF, save to a temporary file first, validate it, back up the old file, replace atomically, then refresh any stale extraction cache for that key.
13. Scan saved BibTeX notes for mojibake markers such as `\\u9225`, `\\u9470`, `\\u679a`, `\\u00C3`, `\\u00C2`, and replacement characters; repair from DOI or publisher metadata before reporting success.
14. Solve visible simple CAPTCHAs only when the current user has authorized automatic CAPTCHA handling for this workflow.
15. On Windows, use PowerShell-native syntax in examples and commands. Do not use Bash heredocs, process substitution, or Unix-only path assumptions.

## Citation

Use Google Scholar for BibTeX when it is available. If Scholar shows automated-query protection, use the local `.bib` entry and continue paper discovery through Google Search and publisher pages.

### Google Scholar

Search the exact title. Identify the intended result by title, authors, venue, year, and DOI when visible.

If the result exposes a stable `data-cid`, get the Cite dialog with:

```javascript
const resp = await fetch(
  `https://scholar.google.com/scholar?q=info:${cid}:scholar.google.com/&output=cite`,
  { credentials: "include" }
);
```

Parse `#gs_citi a`, choose the `BibTeX` link, navigate to it when direct fetch is blocked, and read the BibTeX page text.

### Local Bibliography

When Scholar is unavailable, extract the exact entry from the user's local bibliography and save it as `<bibkey>.md`.

Use `scripts/save_bibtex_note.py`:

```powershell
python "scripts/save_bibtex_note.py" `
  --cite-dir "$env:KNOWLEDGE_ROOT/cite" `
  --bibtex-file "<path-to-current.bib>"
```

The Markdown file contains the BibTeX entry text. After saving a BibTeX note, scan it for mojibake. Do not leave corrupted author names, page ranges, or accented characters in the cite folder when the DOI or publisher page can provide clean metadata.

## Paper Source Priority

Use this order:

1. Official publisher open PDF.
2. Official publisher open full-text page printed to PDF.
3. Official publisher closed PDF through HKU eproxy.
4. Official publisher closed full-text page through HKU eproxy printed to PDF.
5. First-page Google Search fallback PDF: arXiv, author/institution PDF, PubMed Central, Zenodo, OSF, ResearchGate, or another high-confidence title-matched PDF.
6. No accessible paper.

Use normal Google Search, DOI pages, and official publisher pages. Google Scholar is for citation capture only when it is available.

For Google Search fallback PDFs, verify the title/author/year match and the saved `%PDF-` bytes. Treat fallback PDFs as replaceable: if official open access or HKU eproxy later provides a PDF, replace the fallback file with the official/HKU PDF after validation.

Keep HKUL Primo Discovery and Primo Research Assistant as explicit one-off availability checks, outside the default paper search workflow.

## Acceptance Gates

Accept a saved PDF only when all applicable gates pass:

- The source URL is official publisher open access, official publisher through HKU eproxy, official preprint server for a preprint DOI, or an explicitly accepted fallback.
- The bytes start with `%PDF-` and meet the configured minimum size.
- First-page text, title, DOI, authors, venue, or year match the intended reference.
- Browser-print PDFs from Chrome/Skia, ResearchGate copies, Research Square preprints, arXiv copies, author PDFs, and institution mirrors remain replaceable for journal articles unless the user explicitly accepts them as final.
- Background HTTP failures, login pages, publisher HTML shells, or `403` responses do not prove HKU access failed. They only show that the background request lacks the visible browser session or the real PDF URL.

When a user supplies an official publisher PDF link copied from the visible page, use it directly as `official-open-pdf` if validation passes. Do not detour through HKU for an open official PDF.

## Provenance Manifest

Maintain a TSV manifest next to the paper folder, named `paper_source_manifest.tsv` unless the user gives another path. A PDF without a row is not trusted as official/HKUL evidence.

Required columns:

```text
key	doi	publisher	source_class	source_url	access_route	hku_preflight	pdf_sha256	bytes	status	checked_at	notes
```

Use these `source_class` values:

- `official-open-pdf`
- `official-open-print`
- `hku-eproxy-pdf`
- `hku-eproxy-print`
- `google-fallback-pdf`
- `official-preprint`
- `unknown-legacy`
- `unavailable`

Use these `hku_preflight` values:

- `not-needed-open`
- `passed-visible-browser`
- `login-needed-user-stopped`
- `failed-visible-browser`
- `not-done`

Use `scripts/record_pdf_source.py` to upsert manifest rows after each successful download, replacement, browser print, fallback, or unavailable result:

```powershell
python "scripts/record_pdf_source.py" `
  --manifest "$env:KNOWLEDGE_ROOT/paper_source_manifest.tsv" `
  --key "cao2025noise2image" `
  --pdf "$env:KNOWLEDGE_ROOT/paper/cao2025noise2image.pdf" `
  --doi "10.1364/OPTICA.538916" `
  --publisher "Optica Publishing Group" `
  --source-class "official-open-pdf" `
  --source-url "https://publisher.example/article.pdf" `
  --access-route "direct official PDF link from visible publisher page" `
  --hku-preflight "not-needed-open" `
  --status "saved-official" `
  --notes "Validated header, DOI, and title."
```

For closed publisher pages, do not save or keep a non-official fallback as final until `hku_preflight` is `passed-visible-browser` or the user explicitly accepts the fallback. If an existing PDF is a browser print, author/institution PDF, arXiv, ResearchGate, Research Square, or other non-publisher copy for a closed journal article, mark it replaceable and keep the official/HKU check in the report.

For legacy folders, run `scripts/audit_pdf_sources.py` to create a local audit TSV from PDF metadata. This audit is a triage aid only; it does not prove HKU access unless the provenance manifest records a visible-browser HKU preflight.

## Access Preflight

Before declaring a closed official source inaccessible or using a non-official fallback, check HKU access in a visible browser.

1. Open the DOI, publisher article page, or publisher PDF page.
2. If the page is closed, route it through HKU eproxy with the bookmarklet or `http://eproxy.lib.hku.hk/login?url=<absolute URL>`.
3. If the browser shows HKU SSO, CAPTCHA, or an institutional login page, stop and wait for the user to finish login in the visible browser.
4. After login, verify the browser landed on an eproxy publisher page or PDF shell.
5. Discover the real PDF URL from the page DOM or embedded PDF iframe when the visible page is a PDF viewer shell.
6. Use cookies from the logged-in browser session for the direct background PDF download.

Do not print, save, or report cookie values. Use them only in-memory for the download request, then clear the environment variable or temporary storage.

## HKU Eproxy

Read `references/hku-eproxy.md` when HKU access is required.

For closed publisher pages, rewrite the current page through HKU eproxy or use the bookmarklet described in `references/hku-eproxy.md`. If the page prompts for HKU SSO, wait for user login in the browser.

## Direct PDF Download

Use direct download for article PDF links.

1. Open the article page in the browser.
2. Confirm the exact PDF link from the page DOM or from a user-supplied visible official link.
3. Get current site cookies when the PDF requires the logged-in browser session.
4. Download the PDF in the background with `fetch` or `scripts/download_pdf.py`.
5. Write the bytes to `$env:KNOWLEDGE_ROOT/paper/<bibkey>.tmp.pdf` when replacing an existing file, otherwise to `$env:KNOWLEDGE_ROOT/paper/<bibkey>.pdf`.
6. Verify the file begins with `%PDF-`, record SHA256, and inspect first-page text.

Use `scripts/download_pdf.py` for non-browser HTTP downloads:

```powershell
$env:PDF_COOKIE = "<cookie header if needed>"
python "scripts/download_pdf.py" `
  --url "https://publisher.example/article.pdf" `
  --out "$env:KNOWLEDGE_ROOT/paper/dong2015image.tmp.pdf" `
  --referer "https://publisher.example/article"
Remove-Item Env:PDF_COOKIE
```

## Replacement And Cache Refresh

When upgrading a fallback or browser-print PDF:

1. Save the replacement as `$env:KNOWLEDGE_ROOT/paper/<bibkey>.tmp.pdf`.
2. Validate header, size, first-page text, DOI/title match, and SHA256.
3. Back up the old PDF outside the paper folder or under a timestamped backup folder.
4. Move the temporary PDF to `$env:KNOWLEDGE_ROOT/paper/<bibkey>.pdf`.
5. Upsert `paper_source_manifest.tsv` with the final source route and hash.
6. If the project has derived extraction caches, delete or refresh only the stale per-key cache after verifying the absolute cache path stays inside the intended project root.
7. Re-run the extraction/index command and confirm generated reading artifacts still match the project convention.

For projects that intentionally keep only rendered pages, do not leave extracted `text.md` files or embedded image dumps unless the user asks for them.

## Print Full Text to PDF

Use browser print when the article has a readable full-text page and no working PDF link.

1. Open the official or HKU eproxy full-text article page in the browser.
2. Wait until title, body text, figures, and references render.
3. Open browser print.
4. Select `Microsoft Print to PDF` or the browser's print-to-PDF destination.
5. Save as `$env:KNOWLEDGE_ROOT/paper/<bibkey>.pdf`.
6. Verify the file exists, begins with `%PDF-`, and contains substantial article pages.

The printed PDF is a successful paper source for agent reading when the full-text page is accessible.

## Reporting

Report each reference as:

- BibTeX: saved path and BibTeX key.
- Paper: saved PDF path and validation result, or reason unavailable after visible-browser HKU preflight.
- Source path used: official open PDF, official printed full text, HKU eproxy PDF, HKU eproxy printed full text, Google first-page fallback, or none.
- Provenance: manifest row written or updated, including `source_class`, `access_route`, and `hku_preflight`.
- Upgrade status: state when a fallback PDF was replaced by an official/HKU PDF.

Keep the final summary short and explicit about unresolved papers.
