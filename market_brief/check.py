"""Step 3: check every number and name in the brief against the article it cites.

Run:  python3 -m market_brief.check
Reads:  data/brief_YYYY-MM-DD.md and data/articles_YYYY-MM-DD.csv
Writes: data/brief_YYYY-MM-DD_checked.md  (the brief, marked CHECKED or NOT CHECKED)
        data/check_log.csv                 (one row per problem found, kept across days)
        data/run_log.csv                   (one row per run: counts for Step 5)
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from market_brief.draft import CITATION, load_articles

ROOT = Path(__file__).resolve().parent.parent

# A number such as 4.25, 1,200 or 2.1 (a % or "billion" after it doesn't matter
# for the check: if "2.1" is in the article, "US$2.1 billion" passes on the number).
NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")

# A run of capitalised words, like "DBS", "Bank of England" or "Christine Lagarde".
NAME = re.compile(r"\b[A-Z][A-Za-z&'.-]*(?:\s+(?:of|and|&)?\s*[A-Z][A-Za-z&'.-]*)*")

# Capitalised words that are ordinary English, not names, so they're skipped.
COMMON_WORDS = {
    "a", "an", "the", "this", "that", "these", "those", "it", "its", "in", "on", "at",
    "for", "and", "but", "or", "as", "after", "before", "while", "with", "from", "by",
    "to", "of", "over", "under", "meanwhile", "also", "nothing", "new", "today",
    "top", "stories", "central", "banks", "policy", "asia", "markets", "market",
    "brief", "shares", "stocks", "bonds", "rates", "inflation", "growth",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "monday", "tuesday",
    "wednesday", "thursday", "friday", "saturday", "sunday",
}


@dataclass
class Problem:
    bullet: str
    kind: str      # "no citation", "unknown id", "number", "name"
    detail: str


@dataclass
class Result:
    bullets: int = 0
    numbers_checked: int = 0
    names_checked: int = 0
    problems: list[Problem] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.bullets > 0 and not self.problems


def bullets_of(brief: str) -> list[str]:
    """The lines that start with - or *, which is where the claims are."""
    return [line.strip()[2:].strip() for line in brief.splitlines()
            if line.strip().startswith(("- ", "* "))]


def normalise(text: str) -> str:
    """Lower case, commas out of numbers, so '1,200' matches '1200'."""
    return re.sub(r"(?<=\d),(?=\d)", "", text).lower()


def numbers_in(text: str) -> list[str]:
    return [n.replace(",", "").rstrip(".") for n in NUMBER.findall(text)]


def names_in(text: str) -> list[str]:
    names = []
    for match in NAME.findall(text):
        words = match.split()
        # Drop ordinary words at either end ("The Fed" -> "Fed"), keep inner ones ("Bank of England").
        while words and words[0].lower().strip(".'") in COMMON_WORDS:
            words.pop(0)
        while words and words[-1].lower().strip(".'") in COMMON_WORDS:
            words.pop()
        if words:
            names.append(" ".join(words).strip(".'"))
    return names


def source_text(article: dict) -> str:
    return " ".join([article.get("source", ""), article.get("title", ""),
                     article.get("summary", ""), article.get("published", "")])


def check_brief(brief: str, articles: list[dict]) -> Result:
    by_id = {a["id"]: a for a in articles}
    result = Result()
    for bullet in bullets_of(brief):
        if bullet.lower().startswith("nothing new"):
            continue
        result.bullets += 1
        ids = CITATION.findall(bullet)
        if not ids:
            result.problems.append(Problem(bullet, "no citation", "the bullet cites no article"))
            continue
        unknown = [i for i in ids if i not in by_id]
        for i in unknown:
            result.problems.append(Problem(bullet, "unknown id", f"{i} isn't in today's articles"))
        cited = normalise(" ".join(source_text(by_id[i]) for i in ids if i in by_id))
        claim = CITATION.sub("", bullet)  # don't check the ids themselves
        for n in numbers_in(claim):
            result.numbers_checked += 1
            if not re.search(rf"(?<![\d.]){re.escape(n)}(?!\d|\.\d)", cited):
                result.problems.append(Problem(bullet, "number", f"{n} isn't in the cited article"))
        for name in names_in(claim):
            result.names_checked += 1
            # Each word must appear, so "Singapore's DBS" passes on "DBS ... Singapore".
            words = [re.sub(r"'s$", "", w.lower()) for w in name.split()]
            if not all(w in cited for w in words):
                result.problems.append(Problem(bullet, "name", f"'{name}' isn't in the cited article"))
    return result


def mark_brief(brief: str, result: Result) -> str:
    if result.passed:
        stamp = (f"> CHECKED: {result.numbers_checked} numbers and {result.names_checked} "
                 f"names found in their cited articles.")
    else:
        lines = [f"> NOT CHECKED: {len(result.problems)} problem(s). Don't rely on this brief yet."]
        lines += [f"> - {p.kind}: {p.detail}" for p in result.problems]
        stamp = "\n".join(lines)
    return stamp + "\n\n" + brief


def summary_line(result: Result) -> str:
    return (f"Checked {result.bullets} bullets: {result.numbers_checked} numbers, "
            f"{result.names_checked} names, {len(result.problems)} problem(s).")


def append_csv(path: Path, header: list[str], rows: list[list]) -> None:
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new:
            writer.writerow(header)
        writer.writerows(rows)


def main(argv=None) -> int:
    today = date.today().isoformat()
    data = ROOT / "data"
    p = argparse.ArgumentParser(description="Check today's brief against its articles.")
    p.add_argument("--brief", type=Path, default=data / f"brief_{today}.md")
    p.add_argument("--articles", type=Path, default=data / f"articles_{today}.csv")
    args = p.parse_args(argv)

    for path in (args.brief, args.articles):
        if not path.exists():
            print(f"Missing {path}. Run collect and draft first.")
            return 1
    brief = args.brief.read_text(encoding="utf-8")
    result = check_brief(brief, load_articles(args.articles))

    out = args.brief.with_name(args.brief.stem + "_checked.md")
    out.write_text(mark_brief(brief, result), encoding="utf-8")
    append_csv(data / "check_log.csv", ["date", "kind", "detail", "bullet"],
               [[today, x.kind, x.detail, x.bullet] for x in result.problems])
    append_csv(data / "run_log.csv",
               ["date", "bullets", "numbers_checked", "names_checked", "problems", "status"],
               [[today, result.bullets, result.numbers_checked, result.names_checked,
                 len(result.problems), "checked" if result.passed else "not checked"]])

    print(summary_line(result))
    for x in result.problems:
        print(f"  ! {x.kind}: {x.detail}")
    print(f"Saved {out}")
    return 0 if result.passed else 2


if __name__ == "__main__":
    sys.exit(main())
