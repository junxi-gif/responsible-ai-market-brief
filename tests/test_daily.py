"""Tests for the once-a-day command. No key, internet or API call is needed."""
import getpass
import os
import warnings

from market_brief import daily

ARTICLES = """id,source,title,link,published,summary
a111111,Feed,DBS profit rises 5%,https://example.com,2026-12-27,
"""


def test_log_adds_one_dated_line_per_run(tmp_path):
    (tmp_path / "articles_2026-12-27.csv").write_text(ARTICLES, encoding="utf-8")
    (tmp_path / "brief_2026-12-27.md").write_text("- DBS profit rose 5%. [a111111]\n", encoding="utf-8")
    daily.log_result("2026-12-27", tmp_path)
    daily.log_result("2026-12-27", tmp_path)
    line = "2026-12-27 Checked 1 bullets: 1 numbers, 1 names, 0 problem(s).\n"
    assert (tmp_path / "daily_log.txt").read_text(encoding="utf-8") == line * 2


def test_key_is_only_set_during_the_run(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(daily, "ask_for_key", lambda: "fake-key")
    seen, logged = [], []

    def fake_run():
        seen.append(os.environ["ANTHROPIC_API_KEY"])
        return 2  # finished, with a flag

    monkeypatch.setattr(daily.run, "main", fake_run)
    monkeypatch.setattr(daily, "log_result", logged.append)
    assert daily.main() == 2
    assert seen == ["fake-key"]
    assert "ANTHROPIC_API_KEY" not in os.environ
    assert len(logged) == 1


def test_a_stopped_run_logs_nothing(monkeypatch):
    logged = []
    monkeypatch.setattr(daily, "ask_for_key", lambda: "fake-key")
    monkeypatch.setattr(daily.run, "main", lambda: 1)
    monkeypatch.setattr(daily, "log_result", logged.append)
    assert daily.main() == 1
    assert logged == []


def test_stops_if_the_key_cannot_be_hidden(monkeypatch):
    def visible_prompt(_):
        warnings.warn("Can not control echo", getpass.GetPassWarning)
        return "fake-key"

    def must_not_run():
        raise AssertionError("the run started without a hidden key")

    monkeypatch.setattr(daily.getpass, "getpass", visible_prompt)
    monkeypatch.setattr(daily.run, "main", must_not_run)
    assert daily.main() == 1
