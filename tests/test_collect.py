from pathlib import Path
import csv

from market_brief.collect import (
    Article, article_id, clean_text, dedupe, parse_feed, save_csv,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_feed.xml"


def test_clean_text_strips_html_and_entities():
    assert clean_text("<p>Core inflation &amp; <b>1.7%</b></p>") == "Core inflation & 1.7%"


def test_article_id_is_stable_and_short():
    a = article_id("https://example.com/x", "Title")
    assert a == article_id("https://example.com/x", "Other title")  # link wins
    assert a.startswith("a") and len(a) == 7


def test_parse_feed_reads_items_and_skips_empty_titles():
    articles = parse_feed("Sample", str(FIXTURE))
    assert len(articles) == 3                     # the untitled item is skipped
    first = articles[0]
    assert first.source == "Sample"
    assert first.summary.endswith("eased to 1.7%.") and "<" not in first.summary
    assert first.published.startswith("2026-12-24T08:00")


def test_dedupe_drops_same_headline_from_two_outlets():
    articles = dedupe(parse_feed("Sample", str(FIXTURE)))
    titles = [a.title for a in articles]
    assert len(titles) == len(set(titles)) == 2


def test_save_csv_round_trip(tmp_path):
    out = tmp_path / "articles.csv"
    save_csv([Article("a000001", "S", "T", "L", "", "Sum, with comma")], out)
    rows = list(csv.DictReader(open(out, encoding="utf-8")))
    assert rows[0]["summary"] == "Sum, with comma"
    assert list(rows[0]) == ["id", "source", "title", "link", "published", "summary"]
