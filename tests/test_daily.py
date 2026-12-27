"""Tests for the once-a-day command. No key, internet or API call is needed."""
import getpass
import os
import subprocess
import warnings

import pytest

from market_brief import daily

ARTICLES = """id,source,title,link,published,summary
a111111,Feed,DBS profit rises 5%,https://example.com,2026-12-27,
"""


@pytest.fixture(autouse=True)
def no_real_key(monkeypatch):
    """Every test starts with no key, and never touches the real Keychain."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    def empty_keychain(*args, **kwargs):
        return subprocess.CompletedProcess(args, 44, stdout="", stderr="not found")

    monkeypatch.setattr(daily.subprocess, "run", empty_keychain)


def must_not_be_called(*args, **kwargs):
    raise AssertionError("this place should not have been tried")


def test_environment_key_comes_first(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "env-key")
    monkeypatch.setattr(daily, "key_from_keychain", must_not_be_called)
    monkeypatch.setattr(daily, "ask_for_key", must_not_be_called)
    assert daily.find_key() == "env-key"


def test_keychain_key_comes_second(monkeypatch):
    def keychain(command, **kwargs):
        assert command[1:] == ["find-generic-password", "-s", "anthropic-api-key", "-w"]
        assert kwargs["capture_output"]  # otherwise the key would reach the screen
        return subprocess.CompletedProcess(command, 0, stdout="keychain-key\n", stderr="")

    monkeypatch.setattr(daily.subprocess, "run", keychain)
    monkeypatch.setattr(daily, "ask_for_key", must_not_be_called)
    assert daily.find_key() == "keychain-key"


@pytest.mark.parametrize("error", [None, FileNotFoundError(),
                                   subprocess.TimeoutExpired("security", 60)])
def test_prompt_is_the_last_resort(monkeypatch, error):
    if error:  # None keeps the fixture's empty Keychain
        def broken(*args, **kwargs):
            raise error
        monkeypatch.setattr(daily.subprocess, "run", broken)
    monkeypatch.setattr(daily, "ask_for_key", lambda: "typed-key")
    assert daily.find_key() == "typed-key"


def test_an_existing_environment_key_is_left_in_place(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "env-key")
    monkeypatch.setattr(daily.run, "main", lambda: 1)
    daily.main()
    assert os.environ["ANTHROPIC_API_KEY"] == "env-key"


def test_key_is_never_printed_or_logged(monkeypatch, capfd, tmp_path):
    day = daily.date.today().isoformat()
    (tmp_path / f"articles_{day}.csv").write_text(ARTICLES, encoding="utf-8")
    (tmp_path / f"brief_{day}.md").write_text("- DBS profit rose 5%. [a111111]\n", encoding="utf-8")
    real_log = daily.log_result
    monkeypatch.setattr(daily, "key_from_keychain", lambda: "secret-key")
    monkeypatch.setattr(daily.run, "main", lambda: 0)
    monkeypatch.setattr(daily, "log_result", lambda d: real_log(d, tmp_path))
    assert daily.main() == 0
    shown = capfd.readouterr()
    assert "secret-key" not in shown.out + shown.err
    assert all("secret-key" not in f.read_text(encoding="utf-8") for f in tmp_path.iterdir())


def test_log_adds_one_dated_line_per_run(tmp_path):
    (tmp_path / "articles_2026-12-27.csv").write_text(ARTICLES, encoding="utf-8")
    (tmp_path / "brief_2026-12-27.md").write_text("- DBS profit rose 5%. [a111111]\n", encoding="utf-8")
    daily.log_result("2026-12-27", tmp_path)
    daily.log_result("2026-12-27", tmp_path)
    line = "2026-12-27 Checked 1 bullets: 1 numbers, 1 names, 0 problem(s).\n"
    assert (tmp_path / "daily_log.txt").read_text(encoding="utf-8") == line * 2


def test_key_is_only_set_during_the_run(monkeypatch):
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
