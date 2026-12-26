"""Tests for fetching feeds in parallel with a time limit. They use a fake
download function, so they never touch the internet."""
import time
from pathlib import Path

from market_brief.collect import collect

FIXTURE = (Path(__file__).parent / "fixtures" / "sample_feed.xml").read_bytes()


def fake_fetch(url, timeout):
    if url == "slow":
        raise TimeoutError("timed out")
    if url == "broken":
        raise ValueError("404 Not Found")
    if url == "late":
        time.sleep(0.2)  # finishes after the others, but must still print first
    return FIXTURE


def test_a_timed_out_feed_is_skipped_and_the_rest_still_load(capsys):
    feeds = [{"name": "Slow site", "url": "slow"}, {"name": "Good site", "url": "ok"}]
    articles = collect(feeds, fetch=fake_fetch, timeout=10)
    out = capsys.readouterr()
    assert "! Slow site: no answer within 10 seconds, skipped" in out.err
    assert "Good site: 3 articles" in out.out
    assert len(articles) == 2          # the fixture's 3 items, minus one duplicate headline


def test_results_print_in_feeds_toml_order(capsys):
    feeds = [{"name": "Late", "url": "late"}, {"name": "Broken", "url": "broken"},
             {"name": "Quick", "url": "ok"}]
    collect(feeds, fetch=fake_fetch)
    out = capsys.readouterr()
    assert out.out.index("Late") < out.out.index("Quick")
    assert "! Broken: 404 Not Found" in out.err


def test_feeds_download_at_the_same_time():
    def sleepy_fetch(url, timeout):
        time.sleep(0.3)
        return FIXTURE
    feeds = [{"name": f"Feed {i}", "url": str(i)} for i in range(5)]
    start = time.monotonic()
    collect(feeds, fetch=sleepy_fetch)
    assert time.monotonic() - start < 1.0   # one at a time would take 1.5 seconds
