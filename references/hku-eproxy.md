# HKU Eproxy Reference

Use HKU eproxy only when the official source is not open access or direct official access fails due to subscription access.

## Bookmarklet

The user's HKU reload bookmarklet is:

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

- Do not eproxy official open access PDFs.
- Use eproxy for closed official publisher pages before any arXiv or ResearchGate fallback.
- If HKU SSO needs user credentials, ask the user to log in in the in-app browser.
- If an Optica-style or publisher CAPTCHA appears and the user has authorized auto-CAPTCHA for this workflow, solve the visible CAPTCHA and continue.
- After eproxy access is established, use the article page to discover the PDF link, then download in the background. Do not open the PDF in the browser viewer.
