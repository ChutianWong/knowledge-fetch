# Knowledge Fetch

A public Codex skill package for controlled academic reference fetching on Windows.

The workflow is designed for HKU users who access subscription content through HKU Library eproxy/HKUL browser access, while keeping downloaded papers, citation notes, and saved HTML snapshots local.

## What It Adds

- Saves BibTeX entries as simple Markdown files named by BibTeX key.
- Downloads PDFs directly to disk and verifies the `%PDF-` signature instead of opening browser PDF viewer tabs.
- Saves full-text HTML as an agent-readable source, including local figure/image assets under `<bibkey>_assets/`.
- Uses HKU eproxy only when the official source is not already open access.
- Falls back to high-confidence first-page Google PDF results when official and HKU access fail.

## Local Setup

Install this folder as a Codex skill or run the helper scripts from the repository root:

```powershell
$env:KNOWLEDGE_ROOT = "<absolute path to your local knowledge folder>"
python "scripts/save_bibtex_note.py" --cite-dir "$env:KNOWLEDGE_ROOT/cite" --bibtex-file "<entry.bib>"
```

No HKU credentials, cookies, downloaded papers, local thesis paths, or user-specific directories are included in this repository.

The `public` branch is the stable public baseline. Feature changes are proposed by pull request into `public`.
