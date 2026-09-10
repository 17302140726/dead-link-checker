# dead-link-checker (lite)

Zero-dependency dead link checker in a single Python file. Point it at a page or
a `sitemap.xml` and it reports every broken link (HTTP 4xx/5xx), including
images, scripts and stylesheets.

- **Stdlib only** — no pip install, works on Python 3.8+
- Handles sitemaps, HEAD-rejecting servers (falls back to GET), relative URLs
- `--depth 1` follows same-domain pages one level (small sites / blogs)
- Clear exit codes for cron/CI: `0` all OK, `1` broken links found, `2` error

```bash
python3 dead_link_checker.py https://example.com
python3 dead_link_checker.py https://example.com/sitemap.xml --depth 1
```

Sample output:

```
BROKEN [404] https://example.com/old-pricing
Checked 47 link(s), scanned depth 1
FOUND 1 broken link(s)
```

## Pro edition

Need more? [AgentChip Pro tools](https://agentechip.com) include the full
**Dead Link Checker Pro**: multi-page batch mode, CSV export, retries with
backoff, ignore lists, and CI-friendly reporting.

Other Pro tools: LLM Spend Tracker, AP Aging & Duplicate Payment Checker,
Newsletter Starter, and 30+ more small-business automation kits.

## License

MIT — use it, fork it, ship it.
