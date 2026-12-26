# Responsible AI Market Brief

A small Python tool that collects public finance news, asks an AI model for a short daily markets brief, and checks every figure in the brief against the article it cites before anyone reads it.

**Status:** Steps 1 and 2 of 6 done (news collector, AI-drafted brief, tests).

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
```

Never put the key in a file that goes into git.

## Limits

Only public RSS headlines and summaries are used, not full articles. A risk note covering made-up facts, source bias and copyright comes in Step 6.
