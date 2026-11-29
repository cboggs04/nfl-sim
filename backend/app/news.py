"""Team news feed: GET /api/news?team=WAS, merged from ESPN, Google News and the team's official site
(engine/news.py). Each source is fetched in parallel and cached for 5 minutes per team, shared by every visitor;
a source that fails is skipped (its last good copy is kept)."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from engine.live import LiveCache, fetch_scoreboard
from engine.news import fetch_bytes, google_news_url, merge, news_url, parse_espn, parse_rss, team_site_name, team_site_url
from engine.teams import TEAMS

from .schemas import NewsResponse

router = APIRouter(prefix="/api")
_caches: dict[tuple[str, str], LiveCache] = {}
_pool = ThreadPoolExecutor(max_workers=6)


def _sources(team: str):
    """(name, fetch, parse) for each source, in order of preference for duplicate stories."""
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


@router.get("/news", response_model=NewsResponse)
def get_news(team: str):
    """The latest news for one team (our abbreviation, e.g. WAS), newest first, from several outlets."""
    team = team.upper()
    if team not in TEAMS:
        raise HTTPException(404, f"Unknown team '{team}'")
    sources = _sources(team)
    results = list(_pool.map(lambda s: _load(team, *s), sources))
    lists = [r[0] or [] for r in results]
    ok = [r[0] is not None for r in results]
    newest = max((r[1] for r in results), default=0.0)
    return NewsResponse(
        team=team, available=any(ok),
        fetched_at=datetime.fromtimestamp(newest, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if newest else None,
        sources=[{"name": s[0], "ok": k} for s, k in zip(sources, ok)],
        articles=merge(lists))
