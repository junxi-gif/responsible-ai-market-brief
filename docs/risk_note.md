# Risk note: what can go wrong, and what this tool does about it

This tool uses an AI model to draft a markets brief. The model is treated as a draft writer that can be wrong, and the code is responsible for catching its mistakes before anyone relies on the brief.

| Risk | What it looks like | What the tool does | What it doesn't do yet |
|---|---|---|---|
| **Made-up or misquoted facts** | The brief says inflation is 3.1% when the article says 2.7%, or names a bank the article never mentions. | Every bullet must cite an article id. `check.py` confirms each number and name appears in the cited article, logs every miss to `data/check_log.csv` and marks the brief NOT CHECKED. Tests feed it a deliberately wrong brief to prove it catches this. | It checks that a figure appears in the article, not that it's used in the right sense (for example a forecast reported as a result). A person still reads the brief. |
| **Bias in the sources** | All the news comes from a few outlets or one region, so the brief over-weights their view. | Sources are listed openly in `feeds.toml`, mixing central banks (primary sources) with news searches. Each bullet shows which source it came from. | It doesn't measure balance across outlets or regions. |
| **Copyright of article text** | Republishing other publishers' articles. | Only public RSS headlines and short summaries are read, never full articles. Daily output in `data/` is kept out of Git, so article text isn't republished in the public repo. | Briefs are short summaries with links, but anyone sharing them more widely should check each publisher's terms. |
| **Data privacy** | Personal data sent to an AI provider. | The input is public news only. No personal or client data is collected or sent. | Not designed for internal or client data; that would need a data review first. |
| **Secrets leaking** | The API key ends up in the code or on GitHub. | The key is read from the `ANTHROPIC_API_KEY` environment variable. `.env` is ignored by Git, and the GitHub tests never call the API. | Nothing scans commits for keys automatically. |
| **The AI service declines or fails** | A safety check declines the request, or the service is down. | The request falls back to another Claude model if declined; any other stop is reported and no brief is saved. | No retry later in the day. |

## How results are tracked
Each daily run adds a row to `data/run_log.csv`: bullets, numbers and names checked, problems found and whether the brief passed. That log is the evidence for how reliable the drafts are, and it shows which rule or check to improve next.
