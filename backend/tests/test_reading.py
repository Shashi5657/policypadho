import pytest
from sample_pdfs import SAMPLE_POLICY, make_pdf

from policypadho import pdf_reader
from policypadho.clauses import MAX_CHARS, is_heading, split_into_chunks
from policypadho.errors import DocumentRejected
from policypadho.pdf_reader import Page, read_pages


def test_text_keeps_its_page_number():
    pages = read_pages(make_pdf(SAMPLE_POLICY))
    assert [p.number for p in pages] == [1, 2, 3, 4, 5]
    assert "joint replacement surgery are excluded" in " ".join(pages[3].text.split())


def test_chunks_remember_page_and_clause():
    chunks = split_into_chunks(read_pages(make_pdf(SAMPLE_POLICY)))
    knee = next(c for c in chunks if "Knee and hip" in c.text)
    assert (knee.page, knee.heading) == (2, "Section C. Benefits > 3.2 Joint Replacement Surgery")
    wait = next(c for c in chunks if "cataract" in c.text)
    assert (wait.page, wait.heading) == (4, "Section E. Waiting Periods > 5.2 Specified Disease Waiting Period")


def test_a_letter_with_a_title_in_capitals_starts_a_new_section():
    text = "5. Aorta Graft Surgery\nSome text\nB. Specific Exclusions\nNot paid\nE. WAITING PERIOD\nWait 24 months"
    headings = {c.text.split("\n")[-1]: c.heading for c in split_into_chunks([Page(1, text)])}
    assert headings["Not paid"] == "5. Aorta Graft Surgery > B. Specific Exclusions"
    assert headings["Wait 24 months"] == "E. WAITING PERIOD"


def test_roman_numbers_are_headings_only_with_a_title():
    text = "4. Benefits\nI. Death Benefit\nPaid on death\nIV. Maturity Benefit\nPaid at the end\nII. The following are excluded\nWar"
    headings = {c.text.split("\n")[-1]: c.heading for c in split_into_chunks([Page(1, text)])}
    assert headings == {"Paid on death": "4. Benefits > I. Death Benefit", "War": "4. Benefits > IV. Maturity Benefit"}


def test_heading_continues_on_the_next_page():
    chunks = split_into_chunks([Page(1, "4.1 Exclusions\nFirst part"), Page(2, "second part")])
    assert [(c.page, c.heading) for c in chunks] == [(1, "4.1 Exclusions"), (2, "4.1 Exclusions")]


def test_long_text_is_split_without_losing_words():
    words = " ".join(f"word{i}" for i in range(1000))
    chunks = split_into_chunks([Page(1, words)])
    assert all(len(c.text) <= MAX_CHARS for c in chunks)
    assert " ".join(c.text.replace("\n", " ") for c in chunks) == words


@pytest.mark.parametrize("line, expected", [
    ("Section B: Benefits", True),
    ("5.2 Specified Disease Waiting Period", True),
    ("C. Exclusions", True),
    ("3. 30-day waiting period - Code Excl 03", True),
    ("B. Specific Exclusions applicable to Global Health Cover (Emergency Treatments Only)", True),
    ("I. Trip interruption", True),
    ("A. Expenses related to the treatment of a pre-existing Disease (PED) and its direct", False),
    ("N. M. Joshi Marg, Mahalaxmi, Mumbai, Maharashtra - 400011", False),
    ("II. The following are excluded:", False),
    ("24 months of continuous coverage.", False),
    ("30 days from the policy start date", False),
    ("The insurer covers room rent", False),
])
def test_is_heading(line, expected):
    assert is_heading(line) is expected


def test_file_that_is_not_a_pdf_is_rejected():
    with pytest.raises(DocumentRejected, match="not a PDF"):
        read_pages(b"\x89PNG renamed to policy.pdf")


def test_damaged_pdf_is_rejected():
    with pytest.raises(DocumentRejected, match="could not be opened"):
        read_pages(b"%PDF-1.7 broken")


def test_scan_without_text_is_rejected():
    with pytest.raises(DocumentRejected, match="scanned"):
        read_pages(make_pdf([""]))


def test_limits(monkeypatch):
    monkeypatch.setattr(pdf_reader, "MAX_PAGES", 2)
    with pytest.raises(DocumentRejected, match="too many pages"):
        read_pages(make_pdf(SAMPLE_POLICY))
    monkeypatch.setattr(pdf_reader, "MAX_UPLOAD_BYTES", 10)
    with pytest.raises(DocumentRejected, match="too large"):
        read_pages(make_pdf(SAMPLE_POLICY))


def test_repeated_header_is_removed_but_page_text_stays():
    pages = [Page(n, f"Example Insurer\nPage {n} of 5\n1.{n}. Benefit\nText {'abcde'[n - 1]}") for n in range(1, 6)]
    chunks = split_into_chunks(pages)
    assert [c.text for c in chunks] == [f"1.{n}. Benefit\nText {'abcde'[n - 1]}" for n in range(1, 6)]


@pytest.mark.parametrize("line", [
    "75 Lakhs", "5 Open Heart Replacement or Repair of Heart", "4) Uncontrolled type2 diabetes",
    "Section B-3 (Preventive Health Check Up), Sections B-2.9", "Section Plans Optima Suraksha",
])
def test_table_rows_and_references_are_not_headings(line):
    assert not is_heading(line)


def test_lettered_clauses_get_their_own_heading():
    text = """2. Standard Exclusions
h. Excluded Providers: not admissible
i. Treatment for alcoholism
n. Sterility: expenses are excluded
i. Any type of contraception
o. Maternity: childbirth is excluded"""
    # Start at "a" so that the letters are in order, as in a real policy.
    letters = "".join(f"\n{c}. Item {c}: text" for c in "abcdefg")
    middle = "".join(f"\n{c}. Item {c}: text" for c in "jklm")
    text = text.replace("\nh.", f"{letters}\nh.").replace("\nn.", f"{middle}\nn.")
    found = {c.text.split("\n")[0]: c.heading for c in split_into_chunks([Page(1, text)])}
    assert found["o. Maternity: childbirth is excluded"] == "2. Standard Exclusions > o. Maternity"
    # The first "i." is the clause after h; the second is a point inside clause n.
    assert found["i. Treatment for alcoholism"] == "2. Standard Exclusions"
    assert not any(line.startswith("i. Any type") for line in found)


def test_exclusion_of_an_optional_cover_says_what_it_belongs_to():
    text = """SECTION B. BENEFITS
2. Optional Covers
2.9. Global Health Cover
B. Specific Exclusions
Orthopedic treatment is excluded
1. A small numbered list
2. Another small item
2.10. Next Cover
Some text
SECTION C. EXCLUSIONS
1. Waiting Periods
Wait 24 months"""
    headings = {c.text.split("\n")[-1]: c.heading for c in split_into_chunks([Page(1, text)])}
    assert headings["Orthopedic treatment is excluded"] == (
        "SECTION B. BENEFITS > 2. Optional Covers > 2.9. Global Health Cover > B. Specific Exclusions"
    )
    assert headings["Some text"] == "SECTION B. BENEFITS > 2. Optional Covers > 2.10. Next Cover"
    assert headings["Wait 24 months"] == "SECTION C. EXCLUSIONS > 1. Waiting Periods"
