"""Everything that talks to PostgreSQL."""

import atexit
import hashlib
import secrets
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from uuid import UUID

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .clauses import Chunk
from .settings import DATABASE_URL, UPLOAD_LIFETIME_MINUTES

SCHEMA = Path(__file__).with_name("schema.sql")

# A listed policy is open to all; an upload needs its token and must not have expired.
CAN_READ = "(token_hash IS NULL OR (token_hash = %(token_hash)s AND expires_at > now()))"


@dataclass
class FoundChunk:
    position: int
    page: int
    heading: str
    text: str


@lru_cache(maxsize=1)
def _pool() -> ConnectionPool:
    # Opening a connection is slow, so a few stay open and are shared, like pg.Pool in Node.
    pool = ConnectionPool(
        DATABASE_URL, min_size=1, max_size=5, timeout=5, open=True,
        # Online, the database closes sleeping connections, so test one before using it. Its pooler
        # shares connections between servers, so statements are not prepared on one of them.
        check=ConnectionPool.check_connection,
        kwargs={"row_factory": dict_row, "prepare_threshold": None}, configure=register_vector,
    )
    atexit.register(pool.close)
    return pool


@contextmanager
def connect():
    with _pool().connection() as conn:
        yield conn


def create_tables() -> None:
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        conn.execute(SCHEMA.read_text(encoding="utf-8"))


def hash_token(token: str | None) -> str | None:
    # Only the hash is stored, so reading the database does not reveal a working token.
    return hashlib.sha256(token.encode()).hexdigest() if token else None


def save_document(
    *, title: str, category: str, page_count: int, chunks: list[Chunk], vectors: list,
    insurer: str | None = None, source_url: str | None = None, uin: str | None = None,
    pdf: bytes | None = None,    private: bool = False,
) -> tuple[UUID, str | None]:
    """Save a document and its chunks together. Returns its id, and a token if it is private."""
    token = secrets.token_urlsafe(32) if private else None
    with connect() as conn:  # one transaction: everything is saved, or nothing is
        old = None if private else conn.execute(
            "SELECT id FROM documents WHERE token_hash IS NULL AND insurer = %s AND title = %s",
            (insurer, title),
        ).fetchone()
        if old:
            # A newer version of a listed policy keeps its id, so links and favourites still work.
            conn.execute("DELETE FROM chunks WHERE document_id = %s", (old["id"],))
            conn.execute("DELETE FROM ready_answers WHERE document_id = %s", (old["id"],))
            conn.execute(
                """UPDATE documents SET category = %s, source_url = %s, page_count = %s, uin = %s
                   WHERE id = %s""",
                (category, source_url, page_count, uin, old["id"]),
            )
        document_id = old["id"] if old else conn.execute(
            """INSERT INTO documents
                   (title, insurer, category, source_url, page_count, uin, token_hash, expires_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s,
                       CASE WHEN %s THEN now() + make_interval(mins => %s) END)
               RETURNING id""",
            (title, insurer, category, source_url, page_count, uin, hash_token(token),
             private, UPLOAD_LIFETIME_MINUTES),
        ).fetchone()["id"]
        if pdf:
            conn.execute(
                """INSERT INTO policy_files (document_id, pdf) VALUES (%s, %s)
                   ON CONFLICT (document_id) DO UPDATE SET pdf = EXCLUDED.pdf""",
                (document_id, pdf),
            )
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO chunks (document_id, position, page, heading, text, embedding)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [
                    (document_id, i, c.page, c.heading, c.text, v)
                    for i, (c, v) in enumerate(zip(chunks, vectors, strict=True))
                ],
            )
    return document_id, token


def list_policies() -> list[dict]:
    with connect() as conn:
        return conn.execute(
            """SELECT id, title, insurer, category, source_url, page_count, uin,
                      (SELECT count(*) FROM ready_answers WHERE document_id = documents.id) AS ready_count
               FROM documents WHERE token_hash IS NULL ORDER BY insurer, title"""
        ).fetchall()


def get_document(document_id: UUID, token: str | None = None) -> dict | None:
    with connect() as conn:
        return conn.execute(
            f"""SELECT id, title, insurer, category, source_url, page_count, uin,
                       EXISTS (SELECT 1 FROM policy_files WHERE document_id = documents.id) AS has_pdf
                FROM documents WHERE id = %(id)s AND {CAN_READ}""",
            {"id": document_id, "token_hash": hash_token(token)},
        ).fetchone()


def policy_pdf(document_id: UUID) -> bytes | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT pdf FROM policy_files WHERE document_id = %s", (document_id,)
        ).fetchone()
    return row["pdf"] if row else None


def delete_upload(document_id: UUID, token: str) -> bool:
    with connect() as conn:
        return conn.execute(
            "DELETE FROM documents WHERE id = %s AND token_hash = %s", (document_id, hash_token(token))
        ).rowcount > 0


def delete_expired_uploads() -> int:
    with connect() as conn:
        return conn.execute("DELETE FROM documents WHERE expires_at <= now()").rowcount


def nearest_chunks(document_id: UUID, vector, limit: int) -> list[FoundChunk]:
    with connect() as conn:
        rows = conn.execute(
            # <=> is pgvector's distance: smaller means closer in meaning.
            """SELECT position, page, heading, text FROM chunks
               WHERE document_id = %s ORDER BY embedding <=> %s LIMIT %s""",
            (document_id, vector, limit),
        ).fetchall()
    return [FoundChunk(**row) for row in rows]


def keyword_chunks(document_id: UUID, question: str, limit: int) -> list[FoundChunk]:
    """Chunks sharing words with the question. Rare words count more: "cataract" beats "pay"."""
    with connect() as conn:
        rows = conn.execute(
            """WITH doc AS (
                   SELECT position, page, heading, text, tsvector_to_array(words) AS words
                   FROM chunks WHERE document_id = %(id)s
               ), asked AS (
                   SELECT unnest(tsvector_to_array(to_tsvector('english', %(question)s))) AS word
               ), weights AS (
                   SELECT word, power(ln((SELECT count(*) FROM doc) / count(*)::float), 2) AS weight
                   FROM asked JOIN doc ON word = ANY(doc.words) GROUP BY word
               )
               SELECT position, page, heading, text
               FROM doc JOIN weights ON word = ANY(doc.words)
               GROUP BY position, page, heading, text
               ORDER BY sum(weight) DESC, position LIMIT %(limit)s""",
            {"id": document_id, "question": question, "limit": limit},
        ).fetchall()
    return [FoundChunk(**row) for row in rows]


def clauses_named(document_id: UUID, headings: list[str]) -> dict[str, list[FoundChunk]]:
    """All chunks of each named clause, in order. One query for all of them, not one each."""
    clauses: dict[str, list[FoundChunk]] = {heading: [] for heading in headings}
    with connect() as conn:
        rows = conn.execute(
            """SELECT position, page, heading, text FROM chunks
               WHERE document_id = %s AND heading = ANY(%s) ORDER BY position""",
            (document_id, headings),
        ).fetchall()
    for row in rows:
        clauses[row["heading"]].append(FoundChunk(**row))
    return clauses


def same_clause_elsewhere(document_id: UUID, keys: list[str]) -> list[FoundChunk]:
    """Chunks whose own heading starts with one of these, such as "1.6 post-hospitalization"."""
    with connect() as conn:
        rows = conn.execute(
            r"""SELECT position, page, heading, text FROM chunks, unnest(%s::text[]) AS key
                WHERE document_id = %s AND starts_with(
                    lower(regexp_replace(split_part(heading, ' > ', -1), '^([0-9.]*[0-9])\.?\s+', '\1 ')), key)
                ORDER BY position""",
            (keys, document_id),
        ).fetchall()
    return [FoundChunk(**row) for row in rows]
