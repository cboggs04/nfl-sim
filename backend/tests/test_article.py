"""In-site story view: embed rules, article text extraction, the summarizer's handling, and the story route."""
from types import SimpleNamespace

import pytest

from engine import summary as summary_mod
from engine.article import article_text, can_embed

SITE = "nfl-sim-ten.vercel.app"


@pytest.mark.parametrize("headers, ok", [
    ({}, True),
    ({"X-Frame-Options": "DENY"}, False),
    ({"x-frame-options": "SAMEORIGIN"}, False),
    ({"Content-Security-Policy": "default-src 'self'; frame-ancestors 'self' *.espn.com:*"}, False),
    ({"Content-Security-Policy": "frame-ancestors *"}, True),
    ({"Content-Security-Policy": "frame-ancestors https://nfl-sim-ten.vercel.app"}, True),
    ({"Content-Security-Policy": "frame-ancestors *.vercel.app"}, True),
    ({"Content-Security-Policy": "frame-ancestors 'none'"}, False),
    ({"Content-Security-Policy": "default-src 'self'"}, True),           # no frame rule at all
])
def test_can_embed(headers, ok):
    assert can_embed(headers, SITE) is ok


def test_article_text_prefers_the_article_and_skips_junk():
    body = "This is a real paragraph of the story with enough words to count as article text. " * 5
    html = f"""<html><nav><p>{'Menu item that is long enough to pass the filter ' * 2}</p></nav>
      <article><p>{body}</p><p>Share</p><p>{body} Second paragraph.</p><script>var x = "<p>no</p>";</script></article>
      <footer><p>{'Footer text that is long enough to pass the filter ' * 2}</p></footer></html>"""
    t = article_text(html)
    assert t and "real paragraph" in t and "Menu item" not in t and "Footer" not in t and "Share" not in t
    assert article_text("<p>Too short.</p>") is None
    assert article_text("<video></video>") is None


def fake_response(text, stop="end_turn"):
    return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=text)])


def test_summarize_returns_text_or_none(monkeypatch):
    calls = []

    class Client:
        class messages:
            @staticmethod
            def create(**kw):
                calls.append(kw)
                return replies.pop(0)

    monkeypatch.setattr(summary_mod, "_client", Client())
    replies = [fake_response("The Commanders signed a receiver."), fake_response(summary_mod.NOT_AN_ARTICLE),
               fake_response("partial", stop="max_tokens"), fake_response("", stop="refusal")]
    assert summary_mod.summarize("H", "ESPN", "text", "Washington Commanders") == "The Commanders signed a receiver."
    assert summary_mod.summarize("H", "ESPN", "text", "Washington Commanders") is None
    assert summary_mod.summarize("H", "ESPN", "text", "Washington Commanders") is None
    assert summary_mod.summarize("H", "ESPN", "text", "Washington Commanders") is None
    kw = calls[0]
    assert kw["model"] == "claude-haiku-5-5" and "Washington Commanders" in kw["system"] and "Headline: H" in kw["messages"][0]["content"]


def test_story_route(monkeypatch):
    from fastapi.testclient import TestClient
    from app import news
    from app.main import app

    arts = [
        {"id": "a1", "url": "https://www.commanders.com/news/x", "source": "commanders.com", "headline": "Aiyuk signs"},
        {"id": "g1", "url": "https://news.google.com/rss/articles/abc", "source": "Hogs Haven", "headline": "Recap"},
    ]
    monkeypatch.setitem(news._latest, "WAS", arts)
    monkeypatch.setattr(news, "_page", lambda url: (True, "Article text " * 100))
    monkeypatch.setattr(news, "_summaries", news.OrderedDict())
    client = TestClient(app)

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    r = client.get("/api/news/story", params={"team": "was", "id": "a1"}).json()
    assert r["embeddable"] and r["summary_status"] == "off" and r["summary"] is None

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    made = []
    monkeypatch.setattr(news, "summarize", lambda *a: made.append(a) or "A short summary.")
    r = client.get("/api/news/story", params={"team": "WAS", "id": "a1"}).json()
    assert r["summary"] == "A short summary." and r["summary_status"] == "ok" and r["summary_model"] == "claude-haiku-5-5"
    client.get("/api/news/story", params={"team": "WAS", "id": "a1"})
    assert len(made) == 1                                   # cached: written once per article

    r = client.get("/api/news/story", params={"team": "WAS", "id": "g1"}).json()
    assert r["summary_status"] == "google" and not r["embeddable"]
    assert client.get("/api/news/story", params={"team": "WAS", "id": "elsewhere"}).status_code == 404
