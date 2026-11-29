"""AI summaries of news articles for the in-site story view, written by Claude in our own words (facts, not the
outlet's wording), clearly labeled on the page and always linking to the original. No web framework code.

Uses the official Anthropic SDK; needs ANTHROPIC_API_KEY in the environment (without it summaries are simply off).
One summary per article, made on demand when someone opens the story, then cached by the caller.
"""
from __future__ import annotations

import os

MODEL = "claude-haiku-5-5"      # chosen for cost: short factual summaries, written once per article
NOT_AN_ARTICLE = "NO_ARTICLE"

SYSTEM = (
    "You write short summaries of NFL news articles for a fan site's team news page. "
    "Write 3 to 5 sentences of plain prose in your own words that cover the key facts: who, what, when, and why it "
    "matters for the {team}. Use only facts stated in the article text; don't add outside knowledge or opinions. "
    "Don't copy sentences from the article and don't quote more than a few words. "
    "No headline, no preamble, no bullet points, no markdown. "
    f"If the text isn't a news article (a paywall or subscription notice, a cookie banner, a video page with no "
    f"story, or too little content), reply with exactly {NOT_AN_ARTICLE}."
)


def summaries_enabled() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic  # imported lazily: the rest of the backend (and the tests) run without it configured

        _client = anthropic.Anthropic(max_retries=2, timeout=30.0)
    return _client


def summarize(headline: str, outlet: str, text: str, team_name: str) -> str | None:
    """A 3-5 sentence summary, or None when there's nothing to summarize or the API call fails."""
    import anthropic

    try:
        response = _get_client().messages.create(
            model=MODEL,
            max_tokens=1024,
            output_config={"effort": "low"},
            system=SYSTEM.format(team=team_name),
            messages=[{"role": "user", "content": f"Outlet: {outlet}\nHeadline: {headline}\n\nArticle text:\n{text}"}],
        )
    except (anthropic.RateLimitError, anthropic.APIStatusError, anthropic.APIConnectionError):
        return None
    if response.stop_reason in ("refusal", "max_tokens"):
        return None
    out = "".join(b.text for b in response.content if b.type == "text").strip()
    if not out or out == NOT_AN_ARTICLE or NOT_AN_ARTICLE in out[:20]:
        return None
    return out
