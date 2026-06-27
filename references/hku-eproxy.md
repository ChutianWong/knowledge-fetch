# HKU Eproxy Reference

Use HKU eproxy when the official source needs subscription access.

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
- Use eproxy for closed official publisher pages before arXiv or ResearchGate fallback.
- If HKU SSO needs credentials, wait for the user to log in in the browser.
- If an Optica-style or publisher CAPTCHA appears and the user has authorized auto-CAPTCHA for this workflow, solve the visible CAPTCHA and continue.
- After eproxy access is established, use the article page to discover the PDF link, then download in the background.
- If the eproxy article page has readable full text but no working PDF, print the article page to PDF and save it in the paper folder.
