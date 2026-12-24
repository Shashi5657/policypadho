"""Words of a PDF whose joined letters have no name."""

import pytest

from policypadho.ingest import find_uin
from policypadho.pdf_reader import Page
from policypadho.repair import repair_words


@pytest.mark.parametrize("broken, right", [
    ("the speci\ufffded limit", "the specified limit"),
    ("de\ufffdned", "defined"),            # never just "dened"
    ("O\ufffdce", "Office"),
    ("Surge\x1e", "Surgery"),              # never "Surge", which is also a word
    ("a\x1ber", "after"),
    ("Om\x02budsman", "Ombudsman"),        # one word, cut at the end of a line
    ("Paid\x02Up", "Paid-Up"),             # a real hyphen
    ("BENGAL\x02URU", "BENGALURU"),
    ("xq\ufffdzz", "xq\ufffdzz"),          # not recognised: nothing is invented
    ("Rs. 500, 24 months", "Rs. 500, 24 months"),
])
def test_repairs_only_what_it_recognises(broken, right):
    assert repair_words([Page(1, broken), Page(2, "Bengaluru")])[0].text == right


def test_finds_the_version_of_the_policy_and_not_of_an_add_on():
    pages = [Page(1, "UIN: SBIHLIP24141V022324."), Page(2, "SBIHLIP24141V022324, rider 512N351V02")]
    assert find_uin(pages) == "SBIHLIP24141V022324"
    assert find_uin([Page(1, "no number")]) is None
