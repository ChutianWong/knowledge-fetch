---
name: knowledge-fetch
description: Fetch thesis knowledge-base references from Google Scholar or the local bibliography and publishers. Use when Codex needs to save BibTeX entries as Markdown notes under a cite folder, save readable full-text HTML/text when available, download PDFs into a paper folder without opening PDF viewer tabs, use HKU eproxy only for non-open official sources, and fall back to first-page Google Search PDF links when official/HKU access fails.
---

# Knowledge Fetch

Use this skill to build a local paper knowledge base from references. Configure a local knowledge root before running examples:

```powershell
$env:KNOWLEDGE_ROOT = "<absolute path to your local knowledge folder>"
```

The folder layout is:

- BibTeX notes: `$env:KNOWLEDGE_ROOT/cite`
- PDFs: `$env:KNOWLEDGE_ROOT/paper`
- Full-text HTML snapshots, extracted text, and local figure/image assets: `$env:KNOWLEDGE_ROOT/html`

Keep the process controlled. Do not batch-crawl publisher sites. Process references one by one or in a small user-approved batch.

## Core Rules

1. Save the citation before full text. A failed PDF download is acceptable if the BibTeX note is saved.
2. Get BibTeX from Google Scholar's Cite dialog or Scholar cite endpoint, not from publisher metadata unless Scholar fails.
   If Google Scholar triggers bot protection or the user asks to avoid Scholar, stop using Scholar and save the entry from the local BibTeX source such as `main.bib`.
3. Name the citation Markdown file from the BibTeX key: `dong2015image.md`, not `ref01_...md`.
4. Name downloaded source files from the BibTeX key or a clean title slug. Never prefix files with `refXX_`.
5. Prefer official publisher open access. Do not use HKU eproxy for a paper that is already official open access.
6. For closed official pages, use HKU eproxy. If HKU access fails, check first-page Google Search fallback results such as arXiv, author/institution pages, Zenodo, PubMed Central, ResearchGate, or high-confidence PDF links that appear on the first results page.
7. After official access and HKU eproxy both fail, high-confidence first-page Google PDF links may be used even when the page is not an official publisher page. Prefer sources that are frequently indexed, title-matched, author/year-matched, and directly return a valid PDF. Record the fallback URL and why official/HKU access failed. Provenance or risk labels must not block the download once this fallback condition is met.
8. Full-text HTML is a first-class source for agent reading. If official or HKU access provides readable full HTML but no generated PDF, save the HTML snapshot, extracted text, and figure/image assets instead of treating the reference as inaccessible.
9. If no accessible full-text source is found after the allowed fallback search, stop. Do not save an HTML page as a PDF. The BibTeX note is the record of the unresolved reference.
10. When the current user has explicitly authorized automatic CAPTCHA handling for this workflow, solve visible simple CAPTCHAs. Otherwise follow the browser safety confirmation rule before solving a CAPTCHA.

## Workflow

### 1. Save the BibTeX Source

Default to Google Scholar only when it is safe to use. If the user says to avoid Scholar, or Scholar shows CAPTCHA/automated-query protection, do not keep retrying Scholar. Use the local `.bib` entry as the citation source and continue to PDF discovery through normal Google Search plus publisher pages.

#### Google Scholar Path

Use the in-app browser on `https://scholar.google.com/`.

Search with the exact title when available. If the title is noisy, search `title + first author + year`. On the result page, identify the intended result by title, authors, venue, year, and DOI when visible.

For efficiency, if the result exposes a stable `data-cid`, get the Cite dialog via:

```javascript
const resp = await fetch(
  `https://scholar.google.com/scholar?q=info:${cid}:scholar.google.com/&output=cite`,
  { credentials: "include" }
);
```

Parse `#gs_citi a` and choose the `BibTeX` link. If CORS blocks the BibTeX URL on `scholar.googleusercontent.com`, navigate the in-app browser to that BibTeX URL and read `document.body.innerText`.

If `data-cid` is not easy to extract, use the visible Scholar UI: click the quote/Cite button, click `BibTeX`, then read the BibTeX page text.

#### Local BibTeX Fallback

When Scholar is unavailable, extract the exact entry from the user's local bibliography and save it as `<bibkey>.md`. Do not rename it with a reference number.

### 2. Save BibTeX

Run `scripts/save_bibtex_note.py` or write the equivalent output manually.

```powershell
python "scripts/save_bibtex_note.py" `
  --cite-dir "$env:KNOWLEDGE_ROOT/cite" `
  --bibtex-file "<path-to-current.bib>"
```

The Markdown file must contain only the simple BibTeX text unless the user asks for annotations. The filename must be `<bibkey>.md`, where `<bibkey>` is the key after `@article{`, `@inproceedings{`, etc.

### 3. Find the Full-Text Source

Use this priority order:

1. Official publisher open full text: HTML and/or PDF.
2. Official publisher closed full text through HKU eproxy: HTML and/or PDF.
3. First-page Google Search fallback: arXiv, author/institution PDF, PubMed Central, Zenodo, OSF, ResearchGate, or other high-confidence first-page PDF links when official/HKU access fails.
4. No full text.

Use normal Google Search, the result title page, DOI pages, and official publisher pages. Do not use Google Scholar when the user asks to avoid it. Do not use unrelated PDFs, citations, previews, or sources that require a new login unrelated to the user's current authorized access. For first-page PDF fallbacks, verify title/author/year match, verify the saved bytes start with `%PDF-`, and report the source as a Google first-page fallback rather than official open access. Label fallback provenance, but do not convert the label into a manual-approval blocker.

For agent reading, prefer official/HKU full HTML when it exists because it preserves semantic structure, section headings, references, links, figures, and machine-readable text better than many PDFs. Save PDF too when a valid PDF exists, because PDF remains useful for layout, pagination, figures, and offline archival checks. If only HTML exists, saving HTML and extracted text is a successful full-text acquisition.

Do not use HKUL Primo Discovery or Primo Research Assistant as part of the default PDF search workflow. Primo may be used only when the user explicitly asks for a one-off availability check; do not treat Primo records as PDF sources or resolver truth for batch processing.

### 4. Use HKU Eproxy Only When Needed

Read `references/hku-eproxy.md` when HKU access is required.

Do not reload an official open PDF through HKU eproxy. For closed pages, rewrite the current page through HKU eproxy or use the bookmarklet described in `references/hku-eproxy.md`. If the page prompts for HKU SSO, stop for user login unless the user is already logged in.

### 5. Download Without PDF Viewer Tabs

Do not navigate a browser tab directly to a PDF URL just to download it. That opens Chrome's PDF viewer and creates fragile state.

Preferred direct-download pattern:

1. Open the article HTML page in the in-app browser.
2. Confirm the exact PDF link from the page DOM.
3. Get current site cookies with the tab CDP capability when needed.
4. Download the PDF in the background with `fetch` or `scripts/download_pdf.py`.
5. Write the bytes to `$env:KNOWLEDGE_ROOT/paper/<bibkey>.pdf`.
6. Verify the file begins with `%PDF-` and is larger than a small HTML/error page.

Use `scripts/download_pdf.py` for non-browser HTTP downloads:

```powershell
$env:PDF_COOKIE = "<cookie header if needed>"
python "scripts/download_pdf.py" `
  --url "https://publisher.example/article.pdf" `
  --out "$env:KNOWLEDGE_ROOT/paper/dong2015image.pdf" `
  --referer "https://publisher.example/article"
Remove-Item Env:PDF_COOKIE
```

If a publisher returns HTML, a JavaScript challenge, `204`, `403`, or a login page, do not save it as a PDF. Record the failure in the final response and continue to the next allowed source.

### 6. Save Full-Text HTML

When an official or HKU page provides readable full HTML, save it as:

- `$env:KNOWLEDGE_ROOT/html/<bibkey>.html`
- `$env:KNOWLEDGE_ROOT/html/<bibkey>.txt`
- `$env:KNOWLEDGE_ROOT/html/<bibkey>_assets/` for figures, images, and stylesheets that are needed to render the saved HTML offline

The `.html` file should preserve the rendered article snapshot when possible, including figure panels and inline article images. Do not save a bare text-only HTML page when the source page has figures. Download image assets referenced by `img`, `source[srcset]`, and common lazy-image attributes into `<bibkey>_assets/`, then rewrite the saved HTML to use those local relative asset paths. If stylesheets are required for readable layout, save them in the same asset folder when practical. Keep external links as links; only localize rendering assets.

Use `scripts/save_fulltext_html.py` when a direct page URL or a browser-captured HTML snapshot is available:

```powershell
$env:HTML_COOKIE = "<cookie header if needed>"
python "scripts/save_fulltext_html.py" `
  --url "https://publisher.example/article/full" `
  --out-html "$env:KNOWLEDGE_ROOT/html/dong2015image.html" `
  --text-out "$env:KNOWLEDGE_ROOT/html/dong2015image.txt" `
  --access-route "official open"
Remove-Item Env:HTML_COOKIE
```

For HKU/eproxy pages that only render correctly in the logged-in browser, capture the rendered DOM from the browser (`document.documentElement.outerHTML`), save that temporary snapshot, and run the same script with `--html-file <snapshot.html> --base-url <current article URL>`. Verify that the saved `.html` references local files under `<bibkey>_assets/`, that at least the main article figures or image assets were downloaded when figures exist, and that the `.txt` contains the expected title or DOI plus substantial body text, not only an abstract, login page, cookie notice, or citation record.

## Reporting

Report each reference as:

- BibTeX: saved path and BibTeX key.
- HTML/text/assets: saved path, local figure/image asset status, and full-text validation, or reason not saved.
- PDF: saved path and `%PDF-` validation, or reason not saved.
- Source path used: official open, HKU eproxy, Google first-page fallback, or none.

Keep the final summary short and explicit about unresolved full-text sources and PDF-only gaps.
