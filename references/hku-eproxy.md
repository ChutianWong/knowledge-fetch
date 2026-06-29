# HKU Eproxy Reference

Use HKU eproxy only when the official source is not open access or direct official access fails due to subscription access.

## Bookmarklet

The HKU reload bookmarklet is:

```javascript
javascript:if ((navigator.userAgent.indexOf("Opera"))==0) {location.hostname='eproxy.lib.hku.hk/login?url='+location.protocol+'//'+location.hostname;} else {location.href='http://eproxy.lib.hku.hk/login?url='+location.href;}
```

For programmatic navigation, build:

```text
http://eproxy.lib.hku.hk/login?url=<current absolute URL>
```

After HKU SSO, publisher hosts usually become eproxy hosts such as:

```text
publisher-domain-com.eproxy.lib.hku.hk
```

## Rules

- Route official open access PDFs directly.
- Use eproxy for closed official publisher pages before any arXiv, ResearchGate, author-page, institution-mirror, or browser-print fallback.
- For closed official sources, first open eproxy in a visible browser and confirm the login state.
- If HKU SSO needs credentials, wait for the user to log in in the visible browser before deciding access failed.
- If an Optica-style or publisher CAPTCHA appears and the user has authorized auto-CAPTCHA for this workflow, solve the visible CAPTCHA and continue.
- After eproxy access is established, use the article page to discover the PDF link, then download in the background using the current browser session cookies.
- If the publisher PDF page is an HTML shell, inspect embedded iframe/object/link URLs such as `stampPDF/getPDF.jsp` and download the real PDF URL with the browser session cookies.
- If a proxied PDF opens in Chrome's PDF viewer with an empty DOM, treat the current `*.eproxy.lib.hku.hk/*.pdf` URL as the candidate real PDF URL and download it with current browser cookies.
- Never print, save, commit, or report cookie values. Use them only for the immediate PDF request and clear temporary storage afterwards.
- Do not conclude that HKU has no access from a background request that returns an HKU login page, publisher HTML shell, or `403`. It may only mean the request lacks the visible browser session or the real PDF URL.
- If the eproxy article page has readable full text but no working PDF, print the article page to PDF and save it in the paper folder.
- Replace any arXiv, ResearchGate, Research Square, or other fallback PDF when a validated official or HKU eproxy PDF becomes available.
