---
name: knowledge-fetch
description: Fetch references into a local knowledge base. Use when Codex needs to save BibTeX entries under a cite folder, save PDFs under a paper folder, check HKU eproxy login before subscribed publisher access, print readable full-text pages to PDF, and fall back to high-confidence first-page Google PDF results.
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

Limit publisher-site access to individual references or small user-approved batches.

## Core Rules

1. Save the BibTeX note first.
2. Use the BibTeX key as the filename stem for citation and paper files.
3. Use official open access first.
4. Check HKU eproxy login in a visible browser before closed official publisher downloads.
5. Use HKU eproxy for closed official publisher pages when the user has authorized HKU access.
6. Use first-page Google Search PDF results after official access and HKU eproxy fail.
7. Upgrade an existing fallback PDF to an official or HKU PDF when that source becomes accessible.
8. Print a readable full-text article page to PDF when no downloadable PDF is available.
9. Verify saved PDF files by checking the `%PDF-` header and a plausible file size.
10. Solve visible simple CAPTCHAs only when the current user has authorized automatic CAPTCHA handling for this workflow.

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

The Markdown file contains the BibTeX entry text.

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

## Access Preflight

Before declaring a closed official source inaccessible or using a non-official fallback, check HKU access in a visible browser.

1. Open the DOI, publisher article page, or publisher PDF page.
2. If the page is closed, route it through HKU eproxy with the bookmarklet or `http://eproxy.lib.hku.hk/login?url=<absolute URL>`.
3. If the browser shows HKU SSO, CAPTCHA, or an institutional login page, stop and wait for the user to finish login in the visible browser.
4. After login, verify the browser landed on an eproxy publisher page or PDF shell.
5. Discover the real PDF URL from the page DOM or embedded PDF iframe when the visible page is a PDF viewer shell.
6. Use cookies from the logged-in browser session for the direct background PDF download.

Do not conclude that HKU has no access from a background HTTP request that returns a login page, publisher HTML shell, or `403`. That only means the background request lacks a valid browser session or the real PDF URL.

## HKU Eproxy

Read `references/hku-eproxy.md` when HKU access is required.

For closed publisher pages, rewrite the current page through HKU eproxy or use the bookmarklet described in `references/hku-eproxy.md`. If the page prompts for HKU SSO, wait for user login in the browser.

## Direct PDF Download

Use direct download for article PDF links.

1. Open the article page in the browser.
2. Confirm the exact PDF link from the page DOM.
3. Get current site cookies when the PDF requires the logged-in browser session.
4. Download the PDF in the background with `fetch` or `scripts/download_pdf.py`.
5. Write the bytes to `$env:KNOWLEDGE_ROOT/paper/<bibkey>.pdf`.
6. Verify the file begins with `%PDF-`.

Use `scripts/download_pdf.py` for non-browser HTTP downloads:

```powershell
$env:PDF_COOKIE = "<cookie header if needed>"
python "scripts/download_pdf.py" `
  --url "https://publisher.example/article.pdf" `
  --out "$env:KNOWLEDGE_ROOT/paper/dong2015image.pdf" `
  --referer "https://publisher.example/article"
Remove-Item Env:PDF_COOKIE
```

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
- Upgrade status: state when a fallback PDF was replaced by an official/HKU PDF.

Keep the final summary short and explicit about unresolved papers.
