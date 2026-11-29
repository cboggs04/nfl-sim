"""One news article, for the in-site story view: may the original page be shown inside our site, and what is
its readable text (for the AI summary, engine/summary.py)? Pure Python (standard library only), no web code.

The article text is only used to write a short summary in our own words; it is never shown or stored.
"""
from __future__ import annotations

import re
import urllib.request
from html.parser import HTMLParser

MAX_TEXT = 15_000          # characters of article text sent to the summarizer (plenty for a news story)
MIN_TEXT = 600             # less than this is a video page, a paywall or a cookie wall: no summary
MAX_BYTES = 3_000_000


def fetch_page(url: str, timeout: float = 10.0) -> tuple[str, dict[str, str], str]:
    """(final URL after redirects, response headers, HTML)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; nfl-season-simulator/1.0)",
                                               "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        charset = r.headers.get_content_charset() or "utf-8"
        return r.geturl(), dict(r.headers.items()), r.read(MAX_BYTES).decode(charset, "replace")


def can_embed(headers: dict[str, str], site_host: str) -> bool:
    """Whether the publisher lets other sites show this page in a frame (X-Frame-Options / CSP frame-ancestors).
    `site_host`: our site's host name, e.g. "nfl-sim-ten.vercel.app"."""
    h = {k.lower(): v for k, v in headers.items()}
    xfo = (h.get("x-frame-options") or "").strip().lower()
    if xfo in ("deny", "sameorigin") or xfo.startswith("allow-from"):
        return False
    for part in (h.get("content-security-policy") or "").split(";"):
        bits = part.strip().split()
        if not bits or bits[0].lower() != "frame-ancestors":
            continue
        sources = [s.strip("'\"").lower() for s in bits[1:]]
        if "*" in sources or "https:" in sources:
            return True
        return any(_host_matches(site_host, s) for s in sources)
    return True


def _host_matches(host: str, source: str) -> bool:
    s = re.sub(r"^https?://", "", source).split("/")[0].split(":")[0]
    if s.startswith("*."):
        return host.endswith(s[1:])
    return host == s


class _Text(HTMLParser):
    """Collects paragraph text, preferring what's inside <article>, skipping scripts, navigation and asides."""
    SKIP = {"script", "style", "noscript", "nav", "aside", "footer", "header", "form", "figure", "button"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.in_article = 0
        self.in_p = 0
        self.buf: list[str] = []
        self.article: list[str] = []
        self.anywhere: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "article":
            self.in_article += 1
        elif tag == "p":
            self.in_p += 1
            self.buf = []

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag == "article" and self.in_article:
            self.in_article -= 1
        elif tag == "p" and self.in_p:
            self.in_p -= 1
            text = re.sub(r"\s+", " ", "".join(self.buf)).strip()
            if len(text) >= 40:                       # skip captions, bylines, "Share" buttons
                (self.article if self.in_article else self.anywhere).append(text)

    def handle_data(self, data):
        if self.in_p and not self.skip:
            self.buf.append(data)


def article_text(html: str) -> str | None:
    """The article's readable text (paragraphs), or None if there isn't enough to be a news story."""
    p = _Text()
    try:
        p.feed(html)
    except Exception:
        return None
    paras = p.article if sum(map(len, p.article)) >= MIN_TEXT else p.article + p.anywhere
    text = "\n\n".join(dict.fromkeys(paras))          # drop repeated paragraphs, keep order
    return text[:MAX_TEXT] if len(text) >= MIN_TEXT else None
