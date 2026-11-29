"""Team news feed for the "My team" page, merged from several sources. Pure Python (standard library only), no web code.

Sources (all free, no key; read defensively since none of them is a documented API):
  - ESPN's NFL news feed, filtered to the team. It mixes the team's own stories with league-wide ones (betting
    lines, uniforms) tagged with every team, so an ESPN story counts as a team story only when the team is among
    at most TEAM_STORY_MAX_TEAMS NFL teams it is tagged with;
  - Google News search for the team's name (past week): hundreds of outlets, from local papers and TV to team
    blogs, national sites and the team's own site. No images;
  - the team's official site (every NFL team site publishes the same RSS feed at /rss/news), with photos.
The same story often appears in more than one source, so stories are merged by URL and by headline.
"""
from __future__ import annotations

import html
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from .live import ESPN_ALIASES
from .teams import TEAM_NAMES

ESPN_NEWS_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?team={team}&limit={limit}"
ESPN_LEAGUE_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?limit={limit}"
LEAGUE = "NFL"                        # the "Around the league" feed: ESPN's NFL news + a Google News search for "NFL"
# A plain "NFL" search also returns aggregators and non-English sites, so the league feed keeps Google News stories
# only from these national outlets. (Team feeds keep every outlet: local papers and team blogs are the point there.)
LEAGUE_OUTLETS = {
    "NFL.com", "Yahoo Sports", "CBS Sports", "NBC Sports", "ProFootballTalk", "The Athletic", "The New York Times",
    "Sports Illustrated", "AP News", "Associated Press", "USA Today", "USA TODAY", "FOX Sports", "Fox Sports",
    "Bleacher Report", "The Ringer", "The Washington Post", "Reuters", "ESPN", "Los Angeles Times", "Boston Globe",
    "The Boston Globe", "Chicago Tribune", "SB Nation", "Sporting News", "The Sporting News", "Pro Football Focus",
    "PFF", "Pro Football Network", "Spotrac", "Forbes", "New York Post", "Newsweek", "The Wall Street Journal",
}
GOOGLE_NEWS_URL = "https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
TEAM_STORY_MAX_TEAMS = 3
MAX_AGE = timedelta(days=30)          # team-site feeds can carry very old items
MAX_BYTES = 3_000_000                 # don't read more than this from any feed

# Every team's official site (all on the NFL's club platform: the news RSS is at /rss/news).
TEAM_SITES = {
    "ARI": "azcardinals.com", "ATL": "atlantafalcons.com", "BAL": "baltimoreravens.com", "BUF": "buffalobills.com",
    "CAR": "panthers.com", "CHI": "chicagobears.com", "CIN": "bengals.com", "CLE": "clevelandbrowns.com",
    "DAL": "dallascowboys.com", "DEN": "denverbroncos.com", "DET": "detroitlions.com", "GB": "packers.com",
    "HOU": "houstontexans.com", "IND": "colts.com", "JAX": "jaguars.com", "KC": "chiefs.com", "LA": "therams.com",
    "LAC": "chargers.com", "LV": "raiders.com", "MIA": "miamidolphins.com", "MIN": "vikings.com", "NE": "patriots.com",
    "NO": "neworleanssaints.com", "NYG": "giants.com", "NYJ": "newyorkjets.com", "PHI": "philadelphiaeagles.com",
    "PIT": "steelers.com", "SEA": "seahawks.com", "SF": "49ers.com", "TB": "buccaneers.com",
    "TEN": "tennesseetitans.com", "WAS": "commanders.com",
}

_ABBR_BY_NAME = {name: abbr for abbr, name in TEAM_NAMES.items()}
_ESPN_BY_OURS = {ours: espn for espn, ours in ESPN_ALIASES.items() if espn != "JAC"}   # WAS -> WSH, LA -> LAR
_MEDIA_NS = "{http://search.yahoo.com/mrss/}"


# ---------- URLs and fetching ----------

def news_url(team: str, limit: int = 50) -> str:
    """ESPN's news feed filtered to one of our team abbreviations (or the whole league for LEAGUE)."""
    if team == LEAGUE:
        return ESPN_LEAGUE_URL.format(limit=limit)
    return ESPN_NEWS_URL.format(team=_ESPN_BY_OURS.get(team, team).lower(), limit=limit)


def google_news_url(team: str) -> str:
    query = '"NFL" when:1d' if team == LEAGUE else f'"{TEAM_NAMES[team]}" when:7d'   # league news moves faster
    return GOOGLE_NEWS_URL.format(q=urllib.parse.quote_plus(query))


def team_site_url(team: str) -> str:
    return f"https://www.{TEAM_SITES[team]}/rss/news"


def team_site_name(team: str) -> str:
    """"commanders.com": the source label for a team's own site."""
    return TEAM_SITES[team]


def fetch_bytes(url: str, timeout: float = 8.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; nfl-season-simulator/1.0)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(MAX_BYTES)


# ---------- parsing ----------

def _https(url: str) -> str:
    """Feeds sometimes give http:// links (ESPN previews and recaps); every outlet here serves https, and an http page
    can't be shown inside our https site."""
    return "https://" + url[7:] if url.startswith("http://") else url


def _article(**kw) -> dict:
    kw["url"] = _https(kw["url"])
    base = {"description": None, "image": None, "kind": "story", "byline": None, "premium": False, "teams": [],
            "team_story": True}
    base.update(kw)
    return base


def _iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def _rss_date(text: str | None) -> datetime | None:
    try:
        dt = parsedate_to_datetime(text) if text else None
    except (TypeError, ValueError):
        return None
    return dt if dt is None or dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _plain(text: str | None) -> str | None:
    """HTML -> plain text (team-site descriptions can carry markup)."""
    if not text:
        return None
    t = html.unescape(re.sub(r"<[^>]+>", " ", text))
    t = re.sub(r"\s+", " ", t).strip()
    return t or None


def parse_espn(data: dict, team: str) -> list[dict]:
    """ESPN's news JSON -> articles, each marked `team_story` for `team` (our abbreviation)."""
    out = []
    for a in data.get("articles") or []:
        headline = (a.get("headline") or "").strip()
        url = ((a.get("links") or {}).get("web") or {}).get("href")
        if not headline or not url:
            continue
        teams = []
        for c in a.get("categories") or []:
            if c.get("type") == "team":
                abbr = _ABBR_BY_NAME.get((c.get("description") or "").strip())
                if abbr and abbr not in teams:          # NFL teams only (college teams are tagged too)
                    teams.append(abbr)
        imgs = [i for i in a.get("images") or [] if i.get("url")]
        wide = [i for i in imgs if (i.get("width") or 0) >= (i.get("height") or 0)]
        kind = a.get("type") or "Story"
        out.append(_article(
            id=str(a.get("id") or url), headline=headline, url=url, source="ESPN",
            description=(a.get("description") or "").strip() or None,
            published=a.get("published") or a.get("lastModified"),
            image=(wide or imgs or [{}])[0].get("url"),
            kind="video" if kind == "Media" else "recap" if kind == "Recap" else "preview" if kind == "Preview" else "story",
            byline=a.get("byline") or None, premium=bool(a.get("premium")), teams=teams,
            team_story=team == LEAGUE or (team in teams and len(teams) <= TEAM_STORY_MAX_TEAMS)))
    return out


def parse_rss(body: bytes, team: str, source: str | None = None) -> list[dict]:
    """An RSS feed -> articles. `source`: the label for every item (a team site); None reads each item's own
    <source> (Google News, whose titles also end in " - Outlet", which is removed)."""
    root = ET.fromstring(body)
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        url = (it.findtext("link") or "").strip()
        if not title or not url.startswith("http"):
            continue
        outlet = source or (it.findtext("source") or "").strip() or "News"
        if source is None and title.endswith(f" - {outlet}"):
            title = title[: -len(outlet) - 3].strip()
        if outlet in _ABBR_BY_NAME:                  # Google names team sites by team ("Washington Commanders")
            outlet = TEAM_SITES[_ABBR_BY_NAME[outlet]]
        enclosure = it.find("enclosure")
        media = it.find(f"{_MEDIA_NS}content")
        image = None
        for el in (enclosure, media):
            if el is not None and el.get("url") and (el.get("type", "image").startswith("image") or el is media):
                image = el.get("url")
                break
        out.append(_article(
            id=(it.findtext("guid") or url).strip(), headline=html.unescape(title), url=url, source=outlet,
            published=_iso(_rss_date(it.findtext("pubDate"))),
            description=None if source is None else _plain(it.findtext("description")),   # Google's is just links
            image=image, teams=[] if team == LEAGUE else [team]))
    return out


# ---------- merging ----------

def _key(headline: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", headline.lower())[:70]


def league_filter(items: list[dict]) -> list[dict]:
    """Google News league stories from LEAGUE_OUTLETS only."""
    return [a for a in items if a["source"] in LEAGUE_OUTLETS]


def merge(lists: list[list[dict]], now: datetime | None = None, limit: int = 150) -> list[dict]:
    """Merge articles from several sources: drop duplicates (same URL or headline; the copy with a photo and a
    description wins, then the earlier source), drop items dated in the future or older than MAX_AGE, newest first."""
    now = now or datetime.now(timezone.utc)
    best: dict[str, dict] = {}
    urls: set[str] = set()
    for rank, items in enumerate(lists):
        for a in items:
            pub = a.get("published")
            try:
                when = datetime.fromisoformat(pub.replace("Z", "+00:00")) if pub else None
            except ValueError:
                when = None
            if when is None or when > now + timedelta(hours=1) or now - when > MAX_AGE:
                continue
            if a["url"] in urls:
                continue
            urls.add(a["url"])
            k = _key(a["headline"])
            score = (bool(a.get("image")), bool(a.get("description")), -rank)
            old = best.get(k)
            if old is None or score > old[0]:
                best[k] = (score, a)
    out = [a for _, a in best.values()]
    out.sort(key=lambda a: a["published"], reverse=True)
    return out[:limit]
