"""Team news feed: GET /api/news?team=WAS (ESPN's news, split into team stories and league-wide ones by
engine/news.py). Each team's feed is cached for 5 minutes and shared by every visitor."""
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from engine.live import LiveCache, fetch_scoreboard
from engine.news import news_url, parse_news
from engine.teams import TEAMS

from .schemas import NewsResponse

router = APIRouter(prefix="/api")
_caches: dict[str, LiveCache] = {}


@router.get("/news", response_model=NewsResponse)
def get_news(team: str):
    """The latest news for one team (our abbreviation, e.g. WAS), newest first."""
    team = team.upper()
    if team not in TEAMS:
        raise HTTPException(404, f"Unknown team '{team}'")
    cache = _caches.get(team)
    if cache is None:
        url = news_url(team)
        cache = _caches[team] = LiveCache(fetch=lambda: fetch_scoreboard(url), ttl_idle=300, states=lambda d: [])
    data, fetched_at, _ = cache.get()
    if not data:
        return NewsResponse(team=team, available=False, fetched_at=None, articles=[])
    try:
        articles = parse_news(data, team)
    except Exception:  # an unexpected shape from the unofficial feed: say "not available" rather than error
        return NewsResponse(team=team, available=False, fetched_at=None, articles=[])
    return NewsResponse(team=team, available=True, articles=articles,
                        fetched_at=datetime.fromtimestamp(fetched_at, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
