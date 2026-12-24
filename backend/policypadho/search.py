"""Find the parts of ONE policy that matter for a question."""

import re
from collections import defaultdict
from uuid import UUID

from .embeddings import embed_query
from .store import FoundChunk, clauses_named, keyword_chunks, nearest_chunks, same_clause_elsewhere

MAX_CHARS = 13000       # about 3,200 tokens; found every expected page in evals (9000 missed 3 of 20)
WHOLE_CLAUSE_CHUNKS = 3  # a clause of up to this many chunks is read in full
CANDIDATES = 10
TOPIC_CHUNKS = 4         # of each topic below, always read: a waiting period often has two versions
TABLE_ROWS_FOR = 2       # for the best clauses that have a row in the plan table, read it too

# People and policies use different words for the same thing.
POLICY_WORDS = {
    r"\b(move|switch|change|shift|transfer|port)\b.*\b(insurer|company|companies|provider)\b":
        "portability: port the policy to other insurers",
    r"\bcancel|money back|\brefund": "cancellation, free look period and refund of premium",
    r"\bpregnan|\bdelivery\b|\bbaby\b|childbirth": "maternity expenses",
    r"already have|\bexisting\b|\bdiabet|\bblood pressure\b": "pre-existing disease waiting period",
    r"\b(day|week)s? (after|of|from)\b|\b(just|recently) bought\b|\bsoon after\b":
        "30-day waiting period: illness within 30 days from the first policy commencement date",
    r"\bcomplain|\breject|\bunhappy\b": "grievance redressal and insurance ombudsman",
    r"\b(late|forgot|forget|miss|missed)\b.*\b(pay|payment|premium|renew|renewal)\b":
        "grace period and renewal",
    r"\b(increase|raise)\b.*\b(cover|coverage|sum|amount)\b": "enhancement of sum insured",
    r"\b(alive|survive|survives|outlive|outlives)\b|\bend of (the|my) (term|policy)\b":
        "maturity benefit and survival benefit payable on the maturity date",
    r"\b(alive|survive|survives|outlive|outlives)\b":
        "the life insured survives till maturity: no benefit is payable and the policy terminates",
    r"\bsuicide|\bown life\b": "suicide exclusion within 12 months",
    r"\bayurved|\bhomeopath|\bunani\b": "AYUSH treatment",
}


def find_relevant(document_id: UUID, question: str) -> list[FoundChunk]:
    rankings = [
        # By meaning: finds "joint replacement" for "knee surgery".
        nearest_chunks(document_id, embed_query(question), CANDIDATES),
        # By exact words: finds "spectacles", which meaning alone can miss.
        keyword_chunks(document_id, question, CANDIDATES),
        # The catch usually sits in another section, many pages away.
        nearest_chunks(
            document_id,
            embed_query(f"exclusions, waiting period and limits for: {question}"),
            CANDIDATES,
        ),
    ]
    topics = [
        nearest_chunks(document_id, embed_query(terms), CANDIDATES)
        for pattern, terms in POLICY_WORDS.items() if re.search(pattern, question.lower())
    ]

    picked: dict[int, FoundChunk] = {}
    size = 0
    # The best of each topic comes first, or it could lose its place to clauses in more lists.
    ranked = _combine([topic[:TOPIC_CHUNKS] for topic in topics])
    ranked += [c for c in _combine([*rankings, *topics]) if c not in ranked]
    clauses = clauses_named(document_id, list({c.heading for c in ranked if c.heading}))
    tables = _table_rows(document_id, ranked)
    for best in ranked:
        # A rule and its list can be in different chunks, so take the whole clause if it is short.
        clause = clauses.get(best.heading, [])
        whole = clause if 1 < len(clause) <= WHOLE_CLAUSE_CHUNKS else [best]
        for chunk in [*whole, *tables.get(best.position, [])]:
            if chunk.position not in picked and size + len(chunk.text) <= MAX_CHARS:
                picked[chunk.position] = chunk
                size += len(chunk.text)
    return sorted(picked.values(), key=lambda c: c.position)


def _table_rows(document_id: UUID, best: list[FoundChunk]) -> dict[int, list[FoundChunk]]:
    """The rule "1.6. Post-Hospitalization Expenses" says 180 days, but row "1.6 Post-Hospitalization"
    of the plan table at the end says that one plan has 60. So a clause brings its row along, and
    the top of the table, which has the names of the plans.
    """
    keys = {c.position: key for c in best if (key := clause_key(c.heading))}
    if not keys:
        return {}
    found = same_clause_elsewhere(document_id, list(set(keys.values())))
    tops = clauses_named(document_id, list({c.heading.rpartition(" > ")[0] for c in found}))
    rows: dict[int, list[FoundChunk]] = {}
    for chunk in best:
        if len(rows) == TABLE_ROWS_FOR:
            break
        for row in found:
            table = row.heading.rpartition(" > ")[0]
            if clause_key(row.heading) == keys.get(chunk.position) and row.heading != chunk.heading:
                rows.setdefault(chunk.position, []).extend([*tops.get(table, [])[:1], row])
    return rows


def clause_key(heading: str) -> str | None:
    """ "SECTION B > 1.6. Post-Hospitalization Expenses" -> "1.6 post-hospitalization" """
    match = re.match(r"(\d+(?:\.\d+)+)\.?\s+([\w-]{3,})", heading.rpartition(" > ")[2])
    return f"{match[1]} {match[2].lower()}" if match else None


def _combine(rankings: list[list[FoundChunk]]) -> list[FoundChunk]:
    """Reciprocal rank fusion: a chunk scores for being near the top, and again in each list."""
    scores: dict[int, float] = defaultdict(float)
    chunks: dict[int, FoundChunk] = {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking):
            scores[chunk.position] += 1 / (20 + rank)
            chunks[chunk.position] = chunk
    return [chunks[p] for p in sorted(scores, key=scores.get, reverse=True)]
