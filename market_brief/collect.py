"""Step 1: collect the day's finance news from RSS feeds into a CSV.

Run:  python -m market_brief.collect
Output: data/articles_YYYY-MM-DD.csv
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import re
import sys
import tomllib
from dataclasses import dataclass, asdict, fields
from datetime import date, datetime, timezone
from pathlib import Path

import feedparser

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Article:
    id: str          # short stable id, e.g. "a3f9c1" (the brief cites this)
    source: str      # feed name from feeds.toml
    title: str
    link: str
    published: str   # ISO 8601 in UTC, or "" if the feed gave none
    summary: str     # plain text, HTML removed


def clean_text(raw: str) -> str:
    """Strip HTML tags and entities and collapse whitespace."""
    no_tags = re.sub(r"<[^>]+>", " ", raw or "")
    text = re.sub(r"\s+", " ", html.unescape(no_tags)).strip()
    return re.sub(r"\s+([.,;:!?%])", r"\1", text)  # "1.7% ." -> "1.7%."


def article_id(link: str, title: str) -> str:
    """Same article -> same id, so the brief's citations stay stable."""
    key = (link or title).strip().lower()
    return "a" + hashlib.sha1(key.encode()).hexdigest()[:6]


def published_iso(entry) -> str:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return ""
    return datetime(*parsed[:6], tzinfo=timezone.utc).isoformat()


def parse_feed(name: str, source) -> list[Article]:
    """source is a URL, a file path or raw XML text; feedparser accepts all three."""
    feed = feedparser.parse(source)
    articles = []
    for entry in feed.entries:
        title = clean_text(entry.get("title", ""))
        link = entry.get("link", "")
        if not title:
            continue
        articles.append(Article(
            id=article_id(link, title),
            source=name,
            title=title,
            link=link,
            published=published_iso(entry),
            summary=clean_text(entry.get("summary", "")),
        ))
    return articles


def dedupe(articles: list[Article]) -> list[Article]:
    """Drop repeats: same id, or the same headline from two feeds."""
    seen_ids, seen_titles, out = set(), set(), []
    for a in articles:
        t = a.title.lower()
        if a.id in seen_ids or t in seen_titles:
            continue
        seen_ids.add(a.id)
        seen_titles.add(t)
        out.append(a)
    return out


def load_feeds(path: Path) -> list[dict]:
    with open(path, "rb") as f:
        return tomllib.load(f)["feeds"]


def save_csv(articles: list[Article], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[fl.name for fl in fields(Article)])
        writer.writeheader()
        for a in articles:
            writer.writerow(asdict(a))


def collect(feeds: list[dict]) -> list[Article]:
    all_articles = []
    for feed in feeds:
        try:
            got = parse_feed(feed["name"], feed["url"])
        except Exception as exc:  # one broken feed should not stop the rest
            print(f"  ! {feed['name']}: {exc}", file=sys.stderr)
            continue
        print(f"  {feed['name']}: {len(got)} articles")
        all_articles.extend(got)
    return dedupe(all_articles)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Collect today's finance news.")
    p.add_argument("--feeds", type=Path, default=ROOT / "feeds.toml")
    p.add_argument("--out", type=Path,
                   default=ROOT / "data" / f"articles_{date.today().isoformat()}.csv")
    args = p.parse_args(argv)

    articles = collect(load_feeds(args.feeds))
    save_csv(articles, args.out)
    print(f"Saved {len(articles)} articles to {args.out}")
    return 0 if articles else 1


if __name__ == "__main__":
    sys.exit(main())
