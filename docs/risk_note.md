# Risk note: what can go wrong, and what this tool does about it

This tool collects public finance headlines, asks an AI model (Claude) to draft a short markets brief, then checks the draft with ordinary code. The model is treated as a draft writer that can be wrong. A person still reads every brief.

## Evidence so far: 26 December 2026
The collector saved 232 articles and sent the newest 80 to the model. The saved brief had 11 bullets. The checker tested **11 numbers and 20 names** and raised **1 flag**, on "US Treasury", so the brief was marked NOT CHECKED. An earlier draft the same day passed with no flags. Two drafts from one day show how the process works, not how reliable it is.

## Main risks

| Risk | What the tool does | What remains |
|---|---|---|
| **Made-up figures.** The model invents or misquotes a number or name. | Every bullet must cite an article id. `check.py` looks for each number and name in the cited article's saved text and logs every miss. Tests use a deliberately wrong brief to confirm it catches planted mistakes. | It checks presence, not meaning. "Fell to 1.9%" passes when the headline says "rises to 1.9%", and "200 million" passes for "200 billion". Short names can match inside other words ("MAS" in "Christmas"). |
| **Wording mismatches.** A correct claim is flagged because it's written differently. | It flags the difference and leaves the decision to a person. Today's flag was this kind: the brief said "US Treasury", the headline "U.S. Treasury". | False alarms take time and could teach readers to ignore flags. Treating "U.S." and "US" as the same is a sensible next fix. |
| **Headline-only sources.** The brief sounds better informed than it is. | The model is told to use only the text supplied and to leave out unsupported points. | All 232 articles today had only a headline: the summary was empty or repeated it. A pass means "matches the headline", not "matches the full story" or "is true". Open the original before relying on a claim. |
| **Source bias.** A few sources shape the whole view. | Feeds are listed openly in `feeds.toml` and include the Federal Reserve and the ECB. | 197 of the 232 articles came from two Google News searches, and 10 of the 11 bullets relied only on them. Google's ranking, the search words and the newest-80 limit all affect what is seen. Balance isn't measured. |
| **Copyright.** Publishers own their headlines and articles. | The tool reads only RSS headlines and summaries, not full articles. Git ignores the daily output in `data/`, so it isn't published with the code. | Headlines are still sent to the AI provider, and bullets can stay close to their wording. Publishers' and feeds' terms haven't been reviewed; do that before sharing briefs. |

## Other controls
- **Privacy:** the input is public news. The tool isn't designed for client or internal data.
- **API key:** it's read from the environment, the macOS Keychain or a hidden prompt, not stored in the code. Nothing scans commits for keys automatically.
- **Service failure:** if no complete draft comes back, no new brief is saved.

## How to use a brief
Treat CHECKED as "the numbers and names were found", never as "correct". Read each flag, compare the bullet with its headline, and open the original article for anything important. `data/run_log.csv` counts every run and `data/check_log.csv` records every flag, so later changes can be based on evidence.
