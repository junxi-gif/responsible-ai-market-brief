"""Step 2: ask Claude to draft a short markets brief from the day's articles.

Run:  python3 -m market_brief.draft
Needs: ANTHROPIC_API_KEY set in your terminal (never in the code or in git).
Reads:  data/articles_YYYY-MM-DD.csv   (made by Step 1)
Writes: data/brief_YYYY-MM-DD.md
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODEL = "claude-opus-5-6"
MAX_ARTICLES = 80  # keeps each run small and cheap; the script says how many it used

SYSTEM_PROMPT = """You write a short daily markets brief for a bank's technology team.

Rules:
- Use only the articles you are given. Do not add facts, numbers or names from memory.
- End every bullet with the id of the article it comes from, in square brackets, like [a3f9c1]. Cite two ids if a bullet uses two articles.
- Copy every number exactly as the article writes it (for example 1.7%, US$2.1 billion, 25 basis points).
- If the articles don't support a point, leave the point out.
- If there is too little news for a brief, say so in one line.

Format, in Markdown:
# Markets brief: <date>
## Top stories
3 to 5 bullets, the most market-moving news first.
## Central banks and policy
1 to 3 bullets, or "Nothing new today."
## Singapore and Asia
1 to 3 bullets, or "Nothing new today."
"""

CITATION = re.compile(r"\[(a[0-9a-f]{6})\]")


def load_articles(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pick_articles(articles: list[dict], limit: int = MAX_ARTICLES) -> list[dict]:
    """Newest first, then keep the first `limit`. Articles with no date go last."""
    ordered = sorted(articles, key=lambda a: a.get("published") or "", reverse=True)
    return ordered[:limit]


def build_prompt(articles: list[dict], day: str) -> str:
    """Turn the articles into one block of text the model can read and cite."""
    lines = [f"Today's date: {day}", f"Articles ({len(articles)}):", ""]
    for a in articles:
        lines.append(f"[{a['id']}] {a['source']} | {a['published'] or 'no date'}")
        lines.append(f"Title: {a['title']}")
        if a.get("summary"):
            lines.append(f"Summary: {a['summary']}")
        lines.append("")
    lines.append("Write today's brief now, following the rules.")
    return "\n".join(lines)


def extract_citations(brief: str) -> set[str]:
    return set(CITATION.findall(brief))


def unknown_citations(brief: str, articles: list[dict]) -> set[str]:
    """Ids the brief cites that aren't in the articles: a first warning sign.
    Step 3 goes further and checks each figure against its article."""
    known = {a["id"] for a in articles}
    return extract_citations(brief) - known


def make_client():
    import anthropic  # imported here so the tests run without the package
    return anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment


def draft_brief(articles: list[dict], day: str, client=None) -> tuple[str, dict]:
    """Returns (brief text, token usage). Raises RuntimeError if no usable brief came back."""
    client = client or make_client()
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_prompt(articles, day)}],
        output_config={"effort": "medium"},
        # If a safety check declines the request, the API retries it on another
        # model inside the same call instead of failing.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason != "end_turn":
        raise RuntimeError(f"No brief: the model stopped with '{response.stop_reason}'.")
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    if not text:
        raise RuntimeError("No brief: the reply had no text.")
    usage = {"input_tokens": response.usage.input_tokens,
             "output_tokens": response.usage.output_tokens}
    return text, usage


def main(argv=None) -> int:
    today = date.today().isoformat()
    p = argparse.ArgumentParser(description="Draft today's markets brief with Claude.")
    p.add_argument("--articles", type=Path, default=ROOT / "data" / f"articles_{today}.csv")
    p.add_argument("--out", type=Path, default=ROOT / "data" / f"brief_{today}.md")
    args = p.parse_args(argv)

    if not args.articles.exists():
        print(f"No articles file at {args.articles}. Run: python3 -m market_brief.collect")
        return 1
    all_articles = load_articles(args.articles)
    articles = pick_articles(all_articles)
    print(f"Using {len(articles)} of {len(all_articles)} articles.")

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY isn't set. In this terminal, type:")
        print('  export ANTHROPIC_API_KEY="your key"')
        return 1

    import anthropic
    try:
        brief, usage = draft_brief(articles, today)
    except RuntimeError as exc:
        print(exc)
        return 1
    except anthropic.AuthenticationError:
        print("The API key was refused. Check you copied the whole key.")
        return 1
    except anthropic.APIConnectionError:
        print("Couldn't reach the API. Check your internet connection.")
        return 1
    except anthropic.APIStatusError as exc:
        print(f"The API returned an error ({exc.status_code}): {exc.message}")
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(brief + "\n", encoding="utf-8")
    print(f"Saved the brief to {args.out}")
    print(f"Tokens used: {usage['input_tokens']} in, {usage['output_tokens']} out")

    bad = unknown_citations(brief, articles)
    if bad:
        print(f"Warning: the brief cites ids that aren't in today's articles: {sorted(bad)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
