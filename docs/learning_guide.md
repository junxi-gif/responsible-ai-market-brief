# Learning guide: Step 1, collecting the news

## What the code does
`market_brief/collect.py` runs in five small moves:

1. **load_feeds** reads `feeds.toml`, a simple settings file listing each feed's name and URL.
2. **parse_feed** asks `feedparser` to download and read one feed. Each `<item>` becomes an `Article`.
3. **clean_text** removes HTML tags like `<b>` and codes like `&amp;`, so the AI later sees plain text.
4. **article_id** turns each article's link into a short code such as `a3f9c1`. The same link always gives the same code. In Step 2 the AI will cite these codes, and in Step 3 the checker uses them to find the right article.
5. **dedupe** drops the same headline published by two outlets, then **save_csv** writes one row per article.

If one feed fails, the script prints a warning and carries on with the others.

## What the tests prove
`tests/test_collect.py` runs the code on a fake feed in `tests/fixtures/sample_feed.xml`, so the tests never depend on the internet. They check HTML is stripped, ids are stable, untitled items are skipped, duplicate headlines are removed and the CSV keeps commas inside a summary intact.

## Key terms
- **RSS feed:** a page in XML that lists a site's latest articles, made for programs to read.
- **Fixture:** saved sample data a test runs against, so results are the same every time.
- **Deterministic id:** an id worked out from the content itself, so rerunning gives the same answer.

## If pytest says "No module named 'market_brief'"
Python only imports code from folders on its search list. A plain `pytest` does not put the project folder on that list, so `from market_brief.collect import ...` in the tests fails. `pyproject.toml` fixes this: its `pythonpath = ["."]` line tells pytest to add the project folder. Running `python3 -m pytest` also works, because `python3 -m` adds the folder you are in.

If your terminal shows both `(.venv)` and `(base)`, two Pythons are switched on: the project's own `.venv` and Anaconda's. Typing `python3 -m pytest` (rather than `pytest`) makes sure the `.venv` one runs, with the packages you installed for this project.

## Your exercise (about 45 minutes)
1. Set it up with the commands in the README and run `pytest`. You should see `5 passed`.
2. Run `python -m market_brief.collect`. Open the CSV in Excel and read 10 rows.
3. Open each URL in `feeds.toml` in your browser. Replace any that fail, and add one Singapore source you like (for example a Business Times or CNA RSS feed).
4. Add a test: put a new `<item>` in the fixture whose title has HTML in it, and assert the title comes out clean. Run `pytest` and watch it pass.
5. Write down in one sentence why the article id matters for Step 3. Bring it to the next session.

---

# Learning guide: Step 2, the AI-drafted brief

## What the code does
`market_brief/draft.py` runs in four moves:

1. **load_articles** reads today's CSV from Step 1, and **pick_articles** keeps the 80 newest so each run stays small and cheap.
2. **build_prompt** writes every article out as `[a3f9c1] source | date`, then its title and summary. Claude sees the id next to each fact, so it can cite it.
3. **draft_brief** sends that text to Claude with `SYSTEM_PROMPT`, the standing rules: use only these articles, copy numbers exactly, and end every bullet with the article id in brackets.
4. **main** saves the brief to `data/brief_YYYY-MM-DD.md`, prints how many tokens it used, and warns if the brief cites an id that isn't in today's articles.

## Why the rules look like that
A model writes fluent text, but it can mix up or invent a number. The citation rule makes every claim traceable to one article. That is what Step 3 builds on: code will open the cited article and check the number is really there.

## What the tests prove
`tests/test_draft.py` uses a **fake client**, a small stand-in for the real Anthropic client that returns a reply we wrote. So the tests run offline, cost nothing and give the same result every time. They check the article order, that every id reaches the prompt, that citations are read correctly, and that a cut-off reply is treated as a failure, not saved as a brief.

## Key terms
- **API key:** a password for the Claude API. It lives in your terminal as `ANTHROPIC_API_KEY`, never in the code.
- **System prompt:** the standing instructions sent with every request.
- **Tokens:** the pieces of text the API counts and bills. One run uses roughly a few thousand.
- **stop_reason:** why the model stopped. Only `end_turn` means it finished normally.
- **Fallbacks:** if a safety check declines the request, the API reruns it on another Claude model in the same call.

## Your exercise (about 30 minutes)
1. Run `python3 -m pytest`. You should now see `10 passed`.
2. Set your key and run `python3 -m market_brief.draft`. Open the brief in VS Code.
3. Pick three bullets. For each, find its id in the CSV and check the number in the bullet is in that article. This is Step 3, done by hand.
4. Change one rule in `SYSTEM_PROMPT` (for example, ask for a "Risks to watch" section), run it again and compare the two briefs.
