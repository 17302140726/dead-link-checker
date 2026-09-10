#!/usr/bin/env python3
"""
dead_link_checker.py — zero-dependency dead link checker for a page or sitemap.
Free lite edition. The Pro edition (multi-page batch mode, CSV export, retries,
ignore lists, CI-friendly exit codes) is available at https://agentechip.com

Usage:
    python3 dead_link_checker.py https://example.com
    python3 dead_link_checker.py https://example.com/sitemap.xml --depth 1

Exit codes: 0 = all links OK, 1 = broken links found, 2 = usage/network error.
Stdlib only (Python 3.8+).
"""
import argparse
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

UA = {"User-Agent": "Mozilla/5.0 (compatible; DeadLinkCheckerLite/1.0)"}
TIMEOUT = 10


class LinkExtractor(HTMLParser):
    """Collects href/src URLs from HTML."""

    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and d.get("href"):
            v = d["href"]
            if not v.startswith(("#", "mailto:", "tel:", "javascript:")):
                self.links.append(v)
        if tag in ("img", "script", "link") and d.get("src") or (tag == "link" and d.get("href")):
            v = d.get("src") or d.get("href")
            if v and not v.startswith(("data:", "#")):
                self.links.append(v)


def fetch(url, method="GET"):
    req = urllib.request.Request(url, headers=UA)
    req.get_method = lambda: method
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.status, resp.read()


def status_of(url):
    """HEAD first, fall back to GET for servers that reject HEAD."""
    try:
        code, _ = fetch(url, "HEAD")
        return code
    except urllib.error.HTTPError as e:
        if e.code in (403, 405, 501):
            try:
                code, _ = fetch(url, "GET")
                return code
            except urllib.error.HTTPError as e2:
                return e2.code
            except Exception:
                return -1
        return e.code
    except Exception:
        return -1


def page_links(page_url, body):
    """Return (resource_urls, same_domain_page_urls). Handles sitemaps too."""
    if page_url.lower().endswith(".xml") or body[:200].lstrip().startswith(b"<?xml"):
        try:
            root = ET.fromstring(body)
            locs = [e.text.strip() for e in root.iter() if e.tag.endswith("loc") and e.text]
            if locs:
                return locs, []
        except ET.ParseError:
            pass
    p = LinkExtractor()
    try:
        p.feed(body.decode("utf-8", errors="replace"))
    except Exception:
        pass
    resources, pages = [], []
    here = urllib.parse.urlparse(page_url)
    for raw in p.links:
        absu = urllib.parse.urljoin(page_url, raw.split("#")[0])
        if not absu.startswith(("http://", "https://")):
            continue
        resources.append(absu)
        u = urllib.parse.urlparse(absu)
        if (u.netloc == here.netloc
                and not u.path.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp", ".css", ".js", ".pdf", ".zip", ".svg", ".ico"))
                and u.path not in ("", "/")):
            pages.append(absu)
    return resources, pages


def main():
    ap = argparse.ArgumentParser(description="Dead link checker (lite)")
    ap.add_argument("url", help="Page URL or sitemap.xml URL")
    ap.add_argument("--depth", type=int, default=0,
                    help="Follow same-domain pages N levels (default 0 = entry page only)")
    args = ap.parse_args()

    try:
        code, body = fetch(args.url)
    except Exception as e:
        print(f"ERROR: cannot fetch {args.url}: {e}")
        return 2
    if code >= 400:
        print(f"ERROR: {args.url} returned HTTP {code}")
        return 2

    checked, broken = 0, []
    seen = set()
    frontier_pages = [args.url]
    depth = 0

    while frontier_pages and depth <= args.depth:
        next_pages = []
        for page in frontier_pages:
            try:
                _, pbody = fetch(page)
            except Exception:
                continue
            resources, subpages = page_links(page, pbody)
            for u in subpages:
                if u not in next_pages and u not in seen:
                    next_pages.append(u)
            for u in resources:
                if u in seen:
                    continue
                seen.add(u)
                checked += 1
                c = status_of(u)
                if c < 200 or c >= 400:
                    broken.append((u, c))
                    print(f"BROKEN [{c}] {u}")
            time.sleep(0.2)  # be polite
        frontier_pages = next_pages[:20]  # cap per level
        depth += 1

    print(f"\nChecked {checked} link(s), scanned depth {min(depth, args.depth)}")
    if broken:
        print(f"FOUND {len(broken)} broken link(s)")
        return 1
    print("All links OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
