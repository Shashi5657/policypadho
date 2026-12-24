import pytest

from policypadho import search, store
from policypadho.clauses import Chunk
from policypadho.embeddings import embed_chunks

FILLER = [Chunk(1, f"1.{n}. Terms", f"The company will pay as per rule {n} in the first year.") for n in range(30)]
WAIT = "1. Waiting Periods > b. Specified Disease"
CHUNKS = [
    *FILLER,
    Chunk(28, WAIT, "Listed conditions are excluded until the expiry of 24 months."),
    Chunk(29, WAIT, "Cataract, hernia, joint replacement surgeries."),
    Chunk(32, "3. Specific Exclusions", "The provision or fitting of spectacles."),
    Chunk(13, "SECTION B > 1.6. Post-Hospitalization Expenses", "Medicines after discharge: 180 days."),
    Chunk(36, "SECTION D > 1.10. Portability", "Port the policy to other insurers 30 days before renewal."),
    Chunk(50, "Plan Chart", "Plans: Secure, Lite"),
    Chunk(50, "Plan Chart > 1.6 Post-Hospitalization 180 days", "1.6 Post-Hospitalization 180 days 60 days"),
]


@pytest.fixture
def document_id(database):
    document_id, token = store.save_document(
        title="test", category="health", page_count=32, chunks=CHUNKS,
        vectors=embed_chunks(CHUNKS), private=True,
    )
    yield document_id
    store.delete_upload(document_id, token)


def test_rare_word_beats_common_words(document_id):
    found = store.keyword_chunks(document_id, "Will the company pay for spectacles in the first year?", 3)
    assert found[0].page == 32


def test_whole_clause_is_read_when_one_part_matches(document_id, monkeypatch):
    monkeypatch.setattr(search, "MAX_CHARS", 400)
    pages = {c.page for c in search.find_relevant(document_id, "cataract")}
    assert {28, 29} <= pages


def test_text_size_limit_is_respected(document_id, monkeypatch):
    monkeypatch.setattr(search, "MAX_CHARS", 200)
    assert sum(len(c.text) for c in search.find_relevant(document_id, "cataract surgery")) <= 200


def test_clause_brings_its_row_of_the_plan_table(document_id):
    found = search.find_relevant(document_id, "How long after discharge are medicines paid?")
    text = " ".join(c.text for c in found)
    assert "180 days 60 days" in text and "Plans: Secure, Lite" in text


def test_everyday_words_find_the_policy_term(document_id, monkeypatch):
    monkeypatch.setattr(search, "CANDIDATES", 3)
    found = search.find_relevant(document_id, "Can I move to another insurance company?")
    assert 36 in {c.page for c in found}
