"""The once-a-day command: find the API key, do the daily run, log the result.

Run:  .venv/bin/python -m market_brief.daily
Adds one line per finished run to data/daily_log.txt, for example:
2026-12-26 Checked 11 bullets: 11 numbers, 20 names, 1 problem(s).

Looks for the key in the ANTHROPIC_API_KEY environment variable, then the macOS
Keychain, then asks for it with a hidden prompt. It never prints or saves the key.
"""
from __future__ import annotations

import getpass
import os
import subprocess
import sys
import warnings
from datetime import date
from pathlib import Path

from market_brief import check, run
from market_brief.draft import load_articles

DATA = Path(__file__).resolve().parent.parent / "data"
KEYCHAIN_COMMAND = ["/usr/bin/security", "find-generic-password",
                    "-s", "anthropic-api-key", "-w"]


def key_from_keychain() -> str:
    """Read the key from the macOS Keychain. Returns "" if it isn't there."""
    try:
        # capture_output keeps the key off the screen: only this program sees it.
        found = subprocess.run(KEYCHAIN_COMMAND, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):  # not a Mac, or the Keychain stayed locked
        return ""
    return found.stdout.strip() if found.returncode == 0 else ""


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


def find_key() -> str:
    """Try each place in order and stop at the first one that has a key."""
    return (os.environ.get("ANTHROPIC_API_KEY", "").strip()
            or key_from_keychain()
            or ask_for_key())


def log_result(day: str, data: Path = DATA) -> None:
    """Add the day's "Checked ..." line, with its date, to daily_log.txt."""
    brief = (data / f"brief_{day}.md").read_text(encoding="utf-8")
    result = check.check_brief(brief, load_articles(data / f"articles_{day}.csv"))
    with open(data / "daily_log.txt", "a", encoding="utf-8") as f:
        f.write(f"{day} {check.summary_line(result)}\n")


def main() -> int:
    key = find_key()
    if not key:
        print("Stopped: no key found or entered.")
        return 1
    day = date.today().isoformat()
    before = os.environ.get("ANTHROPIC_API_KEY")
    os.environ["ANTHROPIC_API_KEY"] = key  # in memory, for this program only
    try:
        status = run.main()
    finally:
        if before is None:
            del os.environ["ANTHROPIC_API_KEY"]
        else:  # it was set before we started, so leave it as we found it
            os.environ["ANTHROPIC_API_KEY"] = before
    if status == 1:  # it stopped before the check, so there is nothing to log
        print("Nothing was added to the daily log.")
        return status
    log_result(day)
    print(f"Added today's result to {DATA / 'daily_log.txt'}")
    return status


if __name__ == "__main__":
    sys.exit(main())
