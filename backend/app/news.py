"""Team news feed: GET /api/news?team=WAS, merged from ESPN, Google News and the team's official site
(engine/news.py). Each source is fetched in parallel and cached for 5 minutes per team, shared by every visitor;
a source that fails is skipped (its last good copy is kept)."""
import os
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from engine.live import LiveCache, fetch_scoreboard
from engine.article import article_text, can_embed, fetch_page
from engine.news import LEAGUE, fetch_bytes, league_filter, google_news_url, merge, news_url, parse_espn, parse_rss, team_site_name, team_site_url
from engine.summary import MODEL as SUMMARY_MODEL, summaries_enabled, summarize
from engine.teams import TEAM_NAMES, TEAMS

from .schemas import NewsResponse, NewsStory

router = APIRouter(prefix="/api")
_caches: dict[tuple[str, str], LiveCache] = {}
_pool = ThreadPoolExecutor(max_workers=6)


def _sources(team: str):
    """(name, fetch, parse) for each source, in order of preference for duplicate stories."""
    if team == LEAGUE:                     # around the league: no team site
        return [
            ("ESPN", lambda: fetch_scoreboard(news_url(team)), lambda d: parse_espn(d, team)),
            ("Google News", lambda: fetch_bytes(google_news_url(team)), lambda b: league_filter(parse_rss(b, team))),
        ]
    site = team_site_name(team)
    return [
        ("ESPN", lambda: fetch_scoreboard(news_url(team)), lambda d: parse_espn(d, team)),
        (site, lambda: fetch_bytes(team_site_url(team)), lambda b: parse_rss(b, team, source=site)),
        ("Google News", lambda: fetch_bytes(google_news_url(team)), lambda b: parse_rss(b, team)),
    ]


def _load(team: str, name: str, fetch, parse) -> tuple[list[dict] | None, float]:
    cache = _caches.get((team, name))
    if cache is None:
        cache = _caches[(team, name)] = LiveCache(fetch=fetch, ttl_idle=300, states=lambda d: [])
    data, fetched_at, _ = cache.get()
    if not data:
        return None, 0.0
    try:
        return parse(data), fetched_at
    except Exception:  # an unexpected shape or broken XML: skip this source
        return None, 0.0


_latest: dict[str, list[dict]] = {}      # each team's last merged feed: the only articles /news/story will open


@router.get("/news", response_model=NewsResponse)
def get_news(team: str):
    """The latest news for one team (our abbreviation, e.g. WAS), or around the league (team=NFL), newest first,
    from several outlets."""
    team = team.upper()
    if team not in TEAMS and team != LEAGUE:
        raise HTTPException(404, f"Unknown team '{team}'")
    sources = _sources(team)
    results = list(_pool.map(lambda s: _load(team, *s), sources))
    lists = [r[0] or [] for r in results]
    ok = [r[0] is not None for r in results]
    newest = max((r[1] for r in results), default=0.0)
    articles = merge(lists)
    _latest[team] = articles
    return NewsResponse(
        team=team, available=any(ok),
        fetched_at=datetime.fromtimestamp(newest, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if newest else None,
        sources=[{"name": s[0], "ok": k} for s, k in zip(sources, ok)],
        articles=articles)


# ---------- one story, for the in-site story view ----------

SITE_HOST = os.environ.get("SITE_HOST", "nfl-sim-ten.vercel.app")   # our site, for the publisher's frame rules
PAGE_TTL = 6 * 3600
SUMMARY_LIMIT_PER_HOUR = 200          # cost guard: new AI summaries per hour across all visitors

_pages: dict[str, tuple[float, bool, str | None]] = {}             # url -> (fetched, embeddable, article text)
_summaries: "OrderedDict[str, str | None]" = OrderedDict()         # url -> summary (None: tried, nothing usable)
_made: list[float] = []
_lock = threading.Lock()


def _page(url: str) -> tuple[bool, str | None]:
    hit = _pages.get(url)
    if hit and time.time() - hit[0] < PAGE_TTL:
        return hit[1], hit[2]
    try:
        _, headers, html = fetch_page(url)
        result = (can_embed(headers, SITE_HOST), article_text(html))
    except Exception:  # unreachable, blocked, timed out: link only
        result = (False, None)
    _pages[url] = (time.time(), *result)
    return result


def _may_summarize() -> bool:
    with _lock:
        now = time.time()
        _made[:] = [t for t in _made if now - t < 3600]
        if len(_made) >= SUMMARY_LIMIT_PER_HOUR:
            return False
        _made.append(now)
        return True


@router.get("/news/story", response_model=NewsStory)
def get_story(team: str, id: str):
    """Whether a story from the team's feed can be shown inside our site, plus an AI summary of it. Only stories
    in the team's current feed can be opened (the server never fetches a page it didn't get from a news feed)."""
    team = team.upper()
    if team not in TEAMS and team != LEAGUE:
        raise HTTPException(404, f"Unknown team '{team}'")
    if team not in _latest:
        get_news(team)
    article = next((a for a in _latest.get(team, []) if a["id"] == id), None)
    if article is None:
        raise HTTPException(404, "That story isn't in the team's feed (it may have aged out). Reload the feed.")
    url = article["url"]
    base = {"id": id, "url": url, "source": article["source"]}
    if url.startswith("https://news.google.com/"):
        return NewsStory(**base, embeddable=False, summary=None, summary_status="google")
    embeddable, text = _page(url)
    if not summaries_enabled():
        return NewsStory(**base, embeddable=embeddable, summary=None, summary_status="off")
    if url not in _summaries:
        summary = None
        if text and _may_summarize():
            summary = summarize(article["headline"], article["source"], text, TEAM_NAMES.get(team, "NFL"))
        if summary is not None or not text:     # don't cache a failed call: the next visitor tries again
            _summaries[url] = summary
            while len(_summaries) > 2000:
                _summaries.popitem(last=False)
        else:
            return NewsStory(**base, embeddable=embeddable, summary=None, summary_status="unavailable")
    summary = _summaries[url]
    return NewsStory(**base, embeddable=embeddable, summary=summary,
                     summary_status="ok" if summary else "unavailable", summary_model=SUMMARY_MODEL if summary else None)
