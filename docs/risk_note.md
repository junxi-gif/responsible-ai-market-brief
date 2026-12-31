# Risk note: what can go wrong, and what this tool does about it

This tool collects public finance headlines, asks an AI model (Claude) to draft a short markets brief, then checks the draft with ordinary code. The model is treated as a draft writer that can be wrong. A person still reads every brief.

## Evidence: 26 to 31 December 2026
The checker tested six drafts over five days: **66 bullets, 64 numbers and 129 names**. It raised **2 flags**, and both were false alarms caused by wording. The 30 December run failed because it couldn't reach the AI service. This is a small trial: it shows how the process works, not how reliable the model is.

## What the checker catches
- A number or name that isn't in the cited article's saved text.
- A bullet with no source, or with an article id that doesn't exist.

Neither flag in the trial was an invented fact. The evidence that it catches those comes from the automated tests, which feed it a deliberately wrong brief.

## What it can miss

| Risk | What we saw or tested | What a person should do |
|---|---|---|
| **Wrong meaning.** It checks presence, not sense. | In a manual check, "fell to 1.9%" passed against "rises to 1.9%", and "200 million" passed against "200 billion". "MAS" matched inside "Christmas". | Compare direction, units and names with the source. |
| **Added opinion.** Claims without a number or name aren't checked. | The 27 December brief passed with a comment the model had added about who the news mattered to. The source didn't say it. | Remove anything the source doesn't support. |
| **Old news.** Dates aren't checked for freshness. | One 26 December article was used in three briefs in a row. | Check publication dates and repeats. |
| **Thin sources.** A pass means "matches the headline". | The saved summaries added nothing beyond the headlines. | Open the original article before relying on a claim. |
| **Source bias.** A few feeds shape the view. | About 85% of articles came from two Google News searches. Only 4 of 55 bullets in the five saved briefs cited a central bank feed. | Ask what's missing, and prefer primary sources. |
| **False alarms.** Correct claims can be flagged. | Both flags: "US" against "U.S.", and "and" against a comma. | Read every flag. Too many could teach people to ignore them. |

## Other controls
- **Copyright:** only RSS headlines and summaries are read, and Git ignores the daily output in `data/`. Publishers' terms haven't been reviewed, so do that before sharing briefs.
- **Privacy:** the input is public news. The tool isn't designed for client or internal data.
- **API key:** read from the environment, the macOS Keychain or a hidden prompt, never stored in the code. Nothing scans commits for keys automatically.
- **Service failure:** if no complete draft comes back, no brief is saved. There is no automatic retry, as 30 December showed.

## Before a brief is used
Treat CHECKED as "the numbers and names were found", never as "correct". A person should read every flag, compare each bullet with its source, open the original for anything important, and decide whether the brief is fit to use. It isn't investment advice.
