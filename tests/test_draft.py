"""Tests for Step 2. They use a fake client, so they never call the real API or cost money."""
from types import SimpleNamespace

import pytest

from market_brief.draft import (
    build_prompt, draft_brief, extract_citations, pick_articles, unknown_citations,
)

ARTICLES = [
    {"id": "a111111", "source": "Fed", "title": "Fed holds rates", "link": "",
     "published": "2026-12-24T08:00:00+00:00", "summary": "Rates stay at 4.25%."},
    {"id": "a222222", "source": "ECB", "title": "ECB wage tracker at 2.7%", "link": "",
     "published": "2026-12-25T09:00:00+00:00", "summary": ""},
    {"id": "a333333", "source": "News", "title": "Undated story", "link": "",
     "published": "", "summary": "No date given."},
]


class FakeClient:
    """Stands in for anthropic.Anthropic(): records the request, returns a canned reply."""
    def __init__(self, text="Brief [a111111]", stop_reason="end_turn"):
        self.request = None
        reply = SimpleNamespace(
            stop_reason=stop_reason,
            content=[SimpleNamespace(type="thinking", thinking=""),
                     SimpleNamespace(type="text", text=text)],
            usage=SimpleNamespace(input_tokens=100, output_tokens=20),
        )
        def create(**kwargs):
            self.request = kwargs
            return reply
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=create))


def test_pick_articles_puts_newest_first_and_undated_last():
    ids = [a["id"] for a in pick_articles(ARTICLES)]
    assert ids == ["a222222", "a111111", "a333333"]
    assert len(pick_articles(ARTICLES, limit=1)) == 1


def test_build_prompt_shows_every_id_and_figure():
    prompt = build_prompt(ARTICLES, "2026-12-26")
    for a in ARTICLES:
        assert f"[{a['id']}]" in prompt
    assert "4.25%" in prompt and "2026-12-26" in prompt


def test_extract_and_unknown_citations():
    brief = "Rates held [a111111]. Wages up [a222222][a999999]."
    assert extract_citations(brief) == {"a111111", "a222222", "a999999"}
    assert unknown_citations(brief, ARTICLES) == {"a999999"}


def test_draft_brief_returns_only_the_text_and_usage():
    client = FakeClient()
    text, usage = draft_brief(ARTICLES, "2026-12-26", client=client)
    assert text == "Brief [a111111]"
    assert usage == {"input_tokens": 100, "output_tokens": 20}
    assert "[a222222]" in client.request["messages"][0]["content"]


def test_draft_brief_raises_when_the_model_stops_early():
    with pytest.raises(RuntimeError, match="max_tokens"):
        draft_brief(ARTICLES, "2026-12-26", client=FakeClient(stop_reason="max_tokens"))
