"""Team news (engine/news.py): parsing ESPN's news feed and splitting team stories from league-wide ones."""
from engine.news import news_url, parse_news


def art(headline, teams, published="2026-11-28T12:00:00Z", kind="Story", url=None, **extra):
    cats = [{"type": "team", "description": t} for t in teams] + [{"type": "athlete", "description": "Someone"}]
    return {"headline": headline, "type": kind, "published": published, "categories": cats,
            "links": {"web": {"href": url or f"https://espn.com/{headline}"}}, **extra}


def test_news_url_uses_espn_abbreviations():
    assert "team=wsh" in news_url("WAS") and "team=lar" in news_url("LA") and "team=kc" in news_url("KC")


def test_team_stories_vs_league_wide():
    every_team = ["Washington Commanders", "Dallas Cowboys", "New York Giants", "Philadelphia Eagles", "Buffalo Bills"]
    data = {"articles": [
        art("Aiyuk joins", ["Washington Commanders"], "2026-11-26T00:00:00Z"),
        art("Week 12 odds", every_team, "2026-11-28T00:00:00Z"),
        art("Recap", ["Cincinnati Bengals", "Washington Commanders"], "2026-11-24T00:00:00Z", kind="Recap"),
        art("Kicker viral", ["Washington Commanders", "Iowa Hawkeyes"], "2026-11-25T00:00:00Z"),   # college team ignored
        art("Clip", ["Washington Commanders"], "2026-11-27T00:00:00Z", kind="Media"),
    ]}
    out = parse_news(data, "WAS")
    assert [a["headline"] for a in out] == ["Week 12 odds", "Clip", "Aiyuk joins", "Kicker viral", "Recap"]   # newest first
    by = {a["headline"]: a for a in out}
    assert not by["Week 12 odds"]["team_story"] and by["Aiyuk joins"]["team_story"] and by["Recap"]["team_story"]
    assert by["Kicker viral"]["teams"] == ["WAS"] and by["Kicker viral"]["team_story"]
    assert by["Clip"]["kind"] == "video" and by["Recap"]["kind"] == "recap"


def test_images_duplicates_and_junk_are_handled():
    data = {"articles": [
        art("A", ["Washington Commanders"], url="https://espn.com/a",
            images=[{"url": "tall.jpg", "width": 300, "height": 600}, {"url": "wide.jpg", "width": 1200, "height": 675}]),
        art("A again", ["Washington Commanders"], url="https://espn.com/a"),     # same story twice
        {"headline": "no link"}, {"links": {"web": {"href": "x"}}}, {},
    ]}
    out = parse_news(data, "WAS")
    assert len(out) == 1 and out[0]["image"] == "wide.jpg"
    assert parse_news({}, "WAS") == []
