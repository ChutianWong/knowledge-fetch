# Google Scholar BibTeX Reference

Use Google Scholar as the source of the BibTeX key and citation note.

## UI Flow

1. Search the exact title.
2. Pick the intended result by title, author, venue, year, and DOI when visible.
3. Click the quote/Cite button.
4. Click `BibTeX`.
5. Read the BibTeX page text.
6. Save it as `<bibkey>.md` in the cite folder.

## Efficient Data-CID Flow

When a result exposes `data-cid`, fetch the cite dialog:

```javascript
const resp = await fetch(
  `https://scholar.google.com/scholar?q=info:${cid}:scholar.google.com/&output=cite`,
  { credentials: "include" }
);
const html = await resp.text();
const doc = new DOMParser().parseFromString(html, "text/html");
const bibtex = [...doc.querySelectorAll("#gs_citi a")]
  .map(a => ({ text: a.textContent.trim(), href: a.href }))
  .find(x => x.text === "BibTeX");
```

Navigate to the BibTeX URL if direct fetch is blocked, then read:

```javascript
document.body.innerText || document.body.textContent || ""
```

## Notes

- Scholar BibTeX often lacks DOI and abstract. Keep the Scholar text unless the user asks for enrichment.
- Use the Scholar-provided BibTeX key for the Markdown filename after sanitizing filesystem-invalid characters.
- Process multiple references sequentially to reduce Scholar CAPTCHA risk.
