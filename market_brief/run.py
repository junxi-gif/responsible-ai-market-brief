"""Step 5: the daily run. Collects the news, drafts the brief, then checks it.

Run:  python3 -m market_brief.run
Each day this adds one row to data/run_log.csv, so after a few days you can see
how often the brief passed its checks and which kinds of mistakes come up.
"""
from __future__ import annotations

import sys

from market_brief import check, collect, draft


def main() -> int:
    print("1/3 Collecting today's news")
    if collect.main([]) != 0:
        print("Stopped: no articles were collected.")
        return 1
    print("\n2/3 Drafting the brief with Claude")
    if draft.main([]) != 0:
        print("Stopped: no brief was drafted.")
        return 1
    print("\n3/3 Checking every number and name")
    status = check.main([])
    print("\nDone. Open data/ to read today's checked brief.")
    return status


if __name__ == "__main__":
    sys.exit(main())
