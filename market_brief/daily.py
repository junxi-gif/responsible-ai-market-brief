"""The once-a-day command: ask for the API key, do the daily run, log the result.

Run:  .venv/bin/python -m market_brief.daily
Adds one line per finished run to data/daily_log.txt, for example:
2026-12-26 Checked 11 bullets: 11 numbers, 20 names, 1 problem(s).
"""
from __future__ import annotations

import getpass
import os
import sys
import warnings
from datetime import date
from pathlib import Path

from market_brief import check, run
from market_brief.draft import load_articles

DATA = Path(__file__).resolve().parent.parent / "data"


def ask_for_key() -> str:
    """Ask for the key without showing it. Returns "" if it can't be hidden."""
    with warnings.catch_warnings():
        # If the terminal can't hide typing, Python only warns. Stop instead.
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass("ANTHROPIC_API_KEY (hidden as you paste): ").strip()
        except getpass.GetPassWarning:
            print("This terminal can't hide the key. Use the Mac Terminal app.")
            return ""


def log_result(day: str, data: Path = DATA) -> None:
    """Add the day's "Checked ..." line, with its date, to daily_log.txt."""
    brief = (data / f"brief_{day}.md").read_text(encoding="utf-8")
    result = check.check_brief(brief, load_articles(data / f"articles_{day}.csv"))
    with open(data / "daily_log.txt", "a", encoding="utf-8") as f:
        f.write(f"{day} {check.summary_line(result)}\n")


def main() -> int:
    key = ask_for_key()
    if not key:
        print("Stopped: no key entered.")
        return 1
    day = date.today().isoformat()
    os.environ["ANTHROPIC_API_KEY"] = key  # in memory, for this program only
    try:
        status = run.main()
    finally:
        del os.environ["ANTHROPIC_API_KEY"]
    if status == 1:  # it stopped before the check, so there is nothing to log
        print("Nothing was added to the daily log.")
        return status
    log_result(day)
    print(f"Added today's result to {DATA / 'daily_log.txt'}")
    return status


if __name__ == "__main__":
    sys.exit(main())
