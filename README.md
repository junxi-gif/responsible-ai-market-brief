# Responsible AI Market Brief

A small Python tool that collects public finance news, asks an AI model for a short daily markets brief, and checks every figure in the brief against the article it cites before anyone reads it.

**Status:** complete, with a short trial from 26 to 31 December 2026. See [Results](#results).

## Why

AI models write fluent summaries but can invent or misquote numbers. In finance a wrong figure is worse than no figure. This project treats the model as a draft writer and makes the code responsible for checking it.

## How it works

1. `collect` reads the RSS feeds in `feeds.toml` and saves the day's articles to `data/articles_YYYY-MM-DD.csv`, each with a short id like `a3f9c1`.
2. `draft` (Step 2) sends the articles to an AI model and asks for a brief where each figure cites an article id.
3. `check` (Step 3) confirms every cited number and company name appears in that article, and logs failures.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m market_brief.collect   # saves today's articles
pytest                           # runs the tests

export ANTHROPIC_API_KEY="your key"   # Windows: set ANTHROPIC_API_KEY=your key
python -m market_brief.draft     # writes data/brief_YYYY-MM-DD.md
python -m market_brief.check     # checks it, writes data/brief_YYYY-MM-DD_checked.md

python -m market_brief.run       # all three in one go
python -m market_brief.daily     # same, but finds the key itself and logs the result
```

`daily` looks for the key in `ANTHROPIC_API_KEY`, then in the macOS Keychain (an item named `anthropic-api-key`), then asks with a hidden prompt.

Never put the key in a file that goes into git.

## Results

Each row is one checked draft from `data/run_log.csv`.

| Date | Bullets | Numbers checked | Names checked | Problems |
|---|---|---|---|---|
| 26 Dec 2026 (first draft) | 11 | 13 | 21 | 0 |
| 26 Dec 2026 (second draft) | 11 | 11 | 20 | 1 |
| 27 Dec 2026 | 11 | 11 | 20 | 0 |
| 28 Dec 2026 | 11 | 7 | 20 | 0 |
| 29 Dec 2026 | 11 | 10 | 19 | 0 |
| 31 Dec 2026 | 11 | 12 | 29 | 1 |

There is no brief for 30 December: the scheduled run couldn't reach the AI service, so it stopped without saving one.

Both flags were wording differences, not invented facts: "US Treasury" where the source wrote "U.S. Treasury" (26 December), and two regulators joined with "and" where the source used a comma (31 December). The checker flagged them for a person to decide. It also has blind spots, which the [risk note](docs/risk_note.md) covers.

## Tests

`pytest` runs 30 tests offline. The Step 2 tests use a fake Claude client, so they cost nothing. GitHub runs the same tests on every push (`.github/workflows/tests.yml`).

## Limits

Only public RSS headlines and summaries are used, not full articles. The check confirms each number and name appears in the cited article, not that it's used correctly, so a person still reads the brief. See the [risk note](docs/risk_note.md).
