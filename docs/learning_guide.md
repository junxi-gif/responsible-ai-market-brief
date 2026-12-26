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

## Speed: one at a time vs all at once
Most of a feed's time is spent **waiting** for the website to reply, not running Python. Read one feed at a time and the waits add up: 40 feeds at 2 seconds each is over a minute, and one site that never replies holds up everything.

`collect` now fixes both:
- **A time limit:** `fetch_bytes` gives each site `FEED_TIMEOUT` (10) seconds. If it doesn't answer, the feed is skipped with a `!` line and the rest carry on.
- **Parallel downloads:** a `ThreadPoolExecutor` starts up to `MAX_WORKERS` (8) downloads at the same time, so the waits overlap. 40 feeds take roughly as long as the 5 slowest, not all 40 added up. `pool.map` still hands back results in `feeds.toml` order, so the printout stays tidy.

`tests/test_collect_parallel.py` checks this with a fake download function: a slow site is skipped, the order holds, and five 0.3-second downloads finish in well under 1.5 seconds.

## Key terms
- **RSS feed:** a page in XML that lists a site's latest articles, made for programs to read.
- **Fixture:** saved sample data a test runs against, so results are the same every time.
- **Thread pool:** a few helpers that each do one download, so several waits happen at once.
- **Timeout:** the longest the code waits for an answer before giving up.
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
1. Run `python3 -m pytest`. You should now see every test pass.
2. Set your key and run `python3 -m market_brief.draft`. Open the brief in VS Code.
3. Pick three bullets. For each, find its id in the CSV and check the number in the bullet is in that article. This is Step 3, done by hand.
4. Change one rule in `SYSTEM_PROMPT` (for example, ask for a "Risks to watch" section), run it again and compare the two briefs.

---

# Learning guide: Step 3, checking every figure

## What the code does
`market_brief/check.py` reads today's brief and articles, then for each bullet:

1. Finds the article ids it cites, like `[a3f9c1]`. A bullet with none, or with an id that isn't in today's articles, is a problem.
2. Pulls out every **number** with a regular expression (`NUMBER`) and confirms the same number appears in the cited article. `2%` doesn't pass on an article that says `2.7%`.
3. Pulls out every **name**, meaning runs of capitalised words like `DBS` or `Bank of England` (`NAME`), skips ordinary words in `COMMON_WORDS`, and confirms each word appears in the cited article.
4. Writes `brief_YYYY-MM-DD_checked.md` with **CHECKED** or **NOT CHECKED** at the top, logs every problem to `data/check_log.csv`, and adds one row of counts to `data/run_log.csv`.

## What the tests prove
`tests/test_check.py` has a correct brief that must pass and a **deliberately wrong** one with four planted mistakes: a wrong number, a name the article never mentions, a bullet with no source and an id that doesn't exist. The test proves the checker catches all four. That test is the core of the responsible-AI story: you don't just trust the checker, you prove it catches mistakes.

## Known weak spot
A capitalised word at the start of a sentence, like "Investors", looks like a name. If the article doesn't use that word, the check flags it even though nothing is wrong. Step 5 is where you'll see how often that happens and decide whether to add words to `COMMON_WORDS`.

## Key terms
- **Regular expression (regex):** a pattern for finding text, like "a digit, then more digits or commas, then maybe a decimal point".
- **False positive:** the check flags something that was actually fine. **False negative:** it misses a real mistake. A good checker keeps false negatives near zero, even at the cost of some false positives.

## Your exercise (about 30 minutes)
1. Run `python3 -m market_brief.check` after a draft. Read the top of the checked brief.
2. Open `tests/test_check.py` and add a fifth mistake to `WRONG_BRIEF`, such as a wrong year. Add an assert that it's caught, and run `python3 -m pytest`.

---

# Learning guide: Step 4, GitHub

## What's ready
- The project already has Git history. Run `git log --oneline` to see the commits.
- `.github/workflows/tests.yml` tells GitHub to install the project and run `pytest` on every push. It never calls Claude, so it needs no key.
- `.gitignore` keeps `.venv`, `.env` and everything in `data/` out of Git, so your key and other publishers' article text never go public.

## When you decide to publish
Making the repo public is your call. When you're ready, I'll walk you through creating it on GitHub and pushing. After that, GitHub shows a green tick next to each commit when the tests pass, which is the evidence a reviewer looks for.

## Key terms
- **Commit:** a saved snapshot with a message saying what changed.
- **CI (continuous integration):** running the tests automatically on every change.

---

# Learning guide: Step 5, daily runs

Run `python3 -m market_brief.run` once a day (it runs collect, draft and check in order). Then open `data/run_log.csv`. After a few days you can say, for example, "over 5 days the checker verified 120 figures and caught 4 problems". That sentence is what goes on your resume and into interviews.

When a problem shows up in `data/check_log.csv`, decide whether the model was wrong (tighten the prompt in `draft.py`) or the check was wrong (adjust `check.py`), and change one thing at a time.

---

# Learning guide: Step 6, the risk note

`docs/risk_note.md` is a first draft covering made-up facts, source bias, copyright, data privacy, leaked secrets and service failures, with what the tool does and doesn't do about each. Read it, change anything you'd say differently, and add what you learn from the daily runs. Being honest in the "doesn't do yet" column is what makes it credible.
