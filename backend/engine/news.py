"""Team news feed for the "My team" page. Pure Python (standard library only), no web code.

Source: ESPN's public NFL news feed (same unofficial source as engine/live.py; every field read defensively).
ESPN's team filter returns that team's own stories mixed with league-wide ones (betting lines, uniforms, power
rankings) that are tagged with every team. Each article lists the teams it is about, so we split them:
  - team stories: the team is among at most TEAM_STORY_MAX_TEAMS NFL teams (its news, previews, recaps);
  - around the league: everything else.
"""
from __future__ import annotations

from .live import ESPN_ALIASES
from .teams import TEAM_NAMES

NEWS_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?team={team}&limit={limit}"
TEAM_STORY_MAX_TEAMS = 3

_ABBR_BY_NAME = {name: abbr for abbr, name in TEAM_NAMES.items()}
_ESPN_BY_OURS = {ours: espn for espn, ours in ESPN_ALIASES.items() if espn != "JAC"}   # WAS -> WSH, LA -> LAR


def news_url(team: str, limit: int = 50) -> str:
    """ESPN's news feed filtered to one of our team abbreviations."""
    return NEWS_URL.format(team=_ESPN_BY_OURS.get(team, team).lower(), limit=limit)


def _image(a: dict) -> str | None:
    imgs = [i for i in a.get("images") or [] if i.get("url")]
    # Prefer a wide header image; fall back to whatever comes first.
    wide = [i for i in imgs if (i.get("width") or 0) >= (i.get("height") or 0)]
    return (wide or imgs or [{}])[0].get("url")


def parse_news(data: dict, team: str) -> list[dict]:
    """ESPN's news JSON -> articles, newest first, each marked `team_story` for `team` (our abbreviation)."""
    out, seen = [], set()
    for a in data.get("articles") or []:
        headline = (a.get("headline") or "").strip()
        url = ((a.get("links") or {}).get("web") or {}).get("href")
        if not headline or not url or url in seen:
            continue
        seen.add(url)
        teams = []
        for c in a.get("categories") or []:
            if c.get("type") == "team":
                abbr = _ABBR_BY_NAME.get((c.get("description") or "").strip())
                if abbr and abbr not in teams:          # NFL teams only (college teams are tagged too)
                    teams.append(abbr)
        kind = a.get("type") or "Story"
        out.append({
            "id": str(a.get("id") or url),
            "headline": headline,
            "description": (a.get("description") or "").strip() or None,
            "published": a.get("published") or a.get("lastModified"),
            "url": url,
            "image": _image(a),
            "kind": "video" if kind == "Media" else "recap" if kind == "Recap" else "preview" if kind == "Preview" else "story",
            "byline": a.get("byline") or None,
            "premium": bool(a.get("premium")),
            "teams": teams,
            "team_story": team in teams and len(teams) <= TEAM_STORY_MAX_TEAMS,
        })
    out.sort(key=lambda x: x["published"] or "", reverse=True)
    return out
