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
