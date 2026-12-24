"""The full path from a PDF to a searchable document. Used by the CLI and by uploads."""

import re
from collections import Counter

from uuid import UUID

from .clauses import split_into_chunks
from .embeddings import embed_chunks
from .guard import check_is_insurance
from .llm import LLM
from .pdf_reader import Page, read_pages
from .repair import repair_words
from .store import save_document


# Health: HDFHLIP25041V062425. Life: 512N351V02.
UIN = re.compile(r"\b(?:[A-Z]{6,8}\d{5}V\d{6}|\d{3}[A-Z]\d{3}V\d{2})\b")


def find_uin(pages: list[Page]) -> str | None:
    """The version number of the policy: the one named most often, as add-ons have their own."""
    found = Counter(uin for page in pages for uin in UIN.findall(page.text))
    return found.most_common(1)[0][0] if found else None


def ingest_pdf(
    data: bytes, *, title: str, llm: LLM, insurer: str | None = None,
    source_url: str | None = None, private: bool = False,
) -> tuple[UUID, str | None]:
    pages = repair_words(read_pages(data))
    category = check_is_insurance(pages, llm)  # stops here if it is not insurance
    chunks = split_into_chunks(pages)
    return save_document(
        title=title, category=category, page_count=len(pages), chunks=chunks,
        vectors=embed_chunks(chunks), insurer=insurer, source_url=source_url,
        uin=find_uin(pages), pdf=None if private else data, private=private,
    )
