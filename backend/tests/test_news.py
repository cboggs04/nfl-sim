"""Team news (engine/news.py): parsing ESPN, Google News and team-site feeds, and merging them."""
from datetime import datetime, timezone

from engine.news import google_news_url, merge, news_url, parse_espn, parse_rss, team_site_name, team_site_url

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


def art(headline, teams, published="2026-11-28T12:00:00Z", kind="Story", url=None, **extra):
    cats = [{"type": "team", "description": t} for t in teams] + [{"type": "athlete", "description": "Someone"}]
    return {"headline": headline, "type": kind, "published": published, "categories": cats,
            "links": {"web": {"href": url or f"https://espn.com/{headline}"}}, **extra}


def test_urls_for_each_source():
    assert "team=wsh" in news_url("WAS") and "team=lar" in news_url("LA") and "team=kc" in news_url("KC")
    assert "%22Washington+Commanders%22" in google_news_url("WAS")
    assert team_site_url("WAS") == "https://www.commanders.com/rss/news" and team_site_name("LA") == "therams.com"


def test_espn_team_stories_vs_league_wide():
    every_team = ["Washington Commanders", "Dallas Cowboys", "New York Giants", "Philadelphia Eagles", "Buffalo Bills"]
    data = {"articles": [
        art("Aiyuk joins", ["Washington Commanders"]),
        art("Week 12 odds", every_team),
        art("Recap", ["Cincinnati Bengals", "Washington Commanders"], kind="Recap"),
        art("Kicker viral", ["Washington Commanders", "Iowa Hawkeyes"]),      # college teams don't count
        art("Clip", ["Washington Commanders"], kind="Media",
            images=[{"url": "tall.jpg", "width": 300, "height": 600}, {"url": "wide.jpg", "width": 1200, "height": 675}]),
        {"headline": "no link"}, {},
    ]}
    by = {a["headline"]: a for a in parse_espn(data, "WAS")}
    assert set(by) == {"Aiyuk joins", "Week 12 odds", "Recap", "Kicker viral", "Clip"}
    assert not by["Week 12 odds"]["team_story"] and by["Aiyuk joins"]["team_story"] and by["Recap"]["team_story"]
    assert by["Kicker viral"]["teams"] == ["WAS"] and by["Clip"]["kind"] == "video" and by["Clip"]["image"] == "wide.jpg"
    assert all(a["source"] == "ESPN" for a in by.values())


GOOGLE = b"""<?xml version="1.0"?><rss><channel>
<item><title>Aiyuk impresses at practice - Hogs Haven</title><link>https://news.google.com/a1</link>
  <pubDate>Sat, 28 Nov 2026 15:05:00 GMT</pubDate><description>&lt;a href="x"&gt;link&lt;/a&gt;</description>
  <source url="https://hogshaven.com">Hogs Haven</source></item>
<item><title>Commanders vs. Cardinals | How to watch - Washington Commanders</title><link>https://news.google.com/a2</link>
  <pubDate>Fri, 27 Nov 2026 13:00:00 GMT</pubDate><source url="https://www.commanders.com">Washington Commanders</source></item>
<item><title>no link</title></item>
</channel></rss>"""

SITE = b"""<?xml version="1.0"?><rss xmlns:media="http://search.yahoo.com/mrss/"><channel>
<item><title>Commanders vs. Cardinals | How to watch</title><link>https://www.commanders.com/news/how-to-watch</link>
  <pubDate>Fri, 27 Nov 2026 13:00:00 GMT</pubDate><description>&lt;p&gt;All the ways to &amp;amp; watch.&lt;/p&gt;</description>
  <enclosure url="https://static.clubs.nfl.com/img.jpg" type="image/jpeg" length="0"/></item>
<item><title>Draft pick from 2022</title><link>https://www.commanders.com/news/old</link>
  <pubDate>Sat, 30 Apr 2022 18:10:58 GMT</pubDate></item>
<item><title>Scheduled for next week</title><link>https://www.commanders.com/news/future</link>
  <pubDate>Sat, 05 Dec 2026 18:00:00 GMT</pubDate></item>
</channel></rss>"""


def test_google_news_titles_and_outlets():
    out = parse_rss(GOOGLE, "WAS")
    assert [(a["headline"], a["source"]) for a in out] == [
        ("Aiyuk impresses at practice", "Hogs Haven"),
        ("Commanders vs. Cardinals | How to watch", "commanders.com")]       # team named by its site
    assert out[0]["published"] == "2026-11-28T15:05:00Z" and out[0]["description"] is None and out[0]["team_story"]


def test_team_site_feed_has_photos_and_plain_descriptions():
    out = parse_rss(SITE, "WAS", source="commanders.com")
    a = out[0]
    assert a["image"] == "https://static.clubs.nfl.com/img.jpg" and a["description"] == "All the ways to & watch."
    assert a["source"] == "commanders.com"


def test_merge_drops_duplicates_old_and_future_items():
    espn = parse_espn({"articles": [art("Aiyuk joins", ["Washington Commanders"], "2026-11-26T00:00:00Z")]}, "WAS")
    site = parse_rss(SITE, "WAS", source="commanders.com")
    google = parse_rss(GOOGLE, "WAS")
    out = merge([espn, site, google], now=NOW)
    heads = [a["headline"] for a in out]
    assert heads == ["Aiyuk impresses at practice", "Commanders vs. Cardinals | How to watch", "Aiyuk joins"]   # newest first
    watch = out[1]
    assert watch["source"] == "commanders.com" and watch["image"]     # the copy with a photo wins over Google's
    assert "Draft pick from 2022" not in heads and "Scheduled for next week" not in heads


def test_broken_feed_raises_so_the_route_can_skip_it():
    import xml.etree.ElementTree as ET
    import pytest
    with pytest.raises(ET.ParseError):
        parse_rss(b"<html>not a feed", "WAS")


def test_league_feed_urls_and_every_story_counts():
    from engine.news import LEAGUE
    assert "team=" not in news_url(LEAGUE) and "%22NFL%22+when%3A1d" in google_news_url(LEAGUE)
    data = {"articles": [art("Power rankings", ["Washington Commanders", "Dallas Cowboys", "New York Giants", "Buffalo Bills"])]}
    assert parse_espn(data, LEAGUE)[0]["team_story"]
    assert parse_rss(GOOGLE, LEAGUE)[0]["teams"] == []


def test_league_feed_keeps_national_outlets_only():
    from engine.news import LEAGUE, league_filter
    items = parse_rss(GOOGLE, LEAGUE)               # Hogs Haven (a team blog) and commanders.com
    assert league_filter(items) == []
    assert league_filter([{"source": "NFL.com"}, {"source": "Some Aggregator"}]) == [{"source": "NFL.com"}]
