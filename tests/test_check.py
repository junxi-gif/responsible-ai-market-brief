"""Tests for Step 3. The key test feeds the checker a deliberately wrong brief and
proves it catches every mistake."""
from market_brief.check import bullets_of, check_brief, mark_brief, names_in, numbers_in

ARTICLES = [
    {"id": "a111111", "source": "ECB press releases", "title": "ECB wage tracker at 2.7% in 2027",
     "link": "", "published": "2026-12-18T09:00:00+00:00",
     "summary": "Negotiated wage growth is expected to ease to 2.7% next year."},
    {"id": "a222222", "source": "Google News", "title": "DBS shares rise 1.2% as STI hits 4,000",
     "link": "", "published": "2026-12-24T02:00:00+00:00",
     "summary": "Singapore's DBS led gains on the Straits Times Index."},
]

GOOD_BRIEF = """# Markets brief: 2026-12-26
## Top stories
- The ECB expects wage growth to ease to 2.7% in 2027 [a111111].
- DBS shares rose 1.2% as the STI reached 4,000 [a222222].
## Central banks and policy
- Nothing new today.
"""

WRONG_BRIEF = """# Markets brief: 2026-12-26
## Top stories
- The ECB expects wage growth of 3.1% in 2027 [a111111].
- OCBC shares rose 1.2% [a222222].
- Oil fell sharply.
- Gold rose 2% [a999999].
"""


def test_numbers_and_names_are_extracted():
    assert numbers_in("rose 1.2% to 4,000 in 2027.") == ["1.2", "4000", "2027"]
    assert "Bank of England" in names_in("The Bank of England held rates")


def test_a_number_must_match_whole():
    brief = "- Wage growth will be 2% next year [a111111]."
    kinds = [p.kind for p in check_brief(brief, ARTICLES).problems]
    assert kinds == ["number"]        # the article says 2.7%, not 2%


def test_bullets_skip_headings():
    assert len(bullets_of(GOOD_BRIEF)) == 3


def test_good_brief_passes():
    result = check_brief(GOOD_BRIEF, ARTICLES)
    assert result.passed, result.problems
    assert result.bullets == 2 and result.numbers_checked == 4


def test_wrong_brief_is_caught():
    result = check_brief(WRONG_BRIEF, ARTICLES)
    kinds = sorted(p.kind for p in result.problems)
    assert not result.passed
    assert "number" in kinds          # 3.1% isn't in the ECB article
    assert "name" in kinds            # OCBC isn't in the DBS article
    assert "no citation" in kinds     # "Oil fell sharply." cites nothing
    assert "unknown id" in kinds      # a999999 doesn't exist
    details = " ".join(p.detail for p in result.problems)
    assert "3.1" in details and "OCBC" in details


def test_marked_brief_says_not_checked():
    result = check_brief(WRONG_BRIEF, ARTICLES)
    assert mark_brief(WRONG_BRIEF, result).startswith("> NOT CHECKED")
    assert mark_brief(GOOD_BRIEF, check_brief(GOOD_BRIEF, ARTICLES)).startswith("> CHECKED")
