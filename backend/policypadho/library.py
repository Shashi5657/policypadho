"""Listed policies: contacts of insurers and ready-made answers."""

from uuid import UUID

from psycopg.types.json import Jsonb

from .store import connect


def insurer_contact(name: str | None) -> dict | None:
    with connect() as conn:
        return conn.execute(
            "SELECT name, website, helpline, email FROM insurers WHERE name = %s", (name,)
        ).fetchone()


def save_contact(name: str, website: str | None, helpline: str | None, email: str | None) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO insurers (name, website, helpline, email) VALUES (%s, %s, %s, %s)
               ON CONFLICT (name) DO UPDATE
               SET website = excluded.website, helpline = excluded.helpline, email = excluded.email""",
            (name, website or None, helpline or None, email or None),
        )


def delete_policy(document_id: UUID) -> bool:
    with connect() as conn:
        return conn.execute(
            "DELETE FROM documents WHERE id = %s AND token_hash IS NULL", (document_id,)
        ).rowcount > 0


def ready_questions(document_id: UUID) -> list[str]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT question FROM ready_answers WHERE document_id = %s ORDER BY question", (document_id,)
        )
        return [row["question"] for row in rows]


def ready_answer(document_id: UUID, question: str) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            """SELECT answer FROM ready_answers
               WHERE document_id = %s AND lower(question) = lower(%s)""",
            (document_id, question.strip()),
        ).fetchone()
    return row["answer"] if row else None


def save_ready_answer(document_id: UUID, question: str, answer: dict) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO ready_answers (document_id, question, answer) VALUES (%s, %s, %s)
               ON CONFLICT (document_id, question) DO UPDATE SET answer = excluded.answer""",
            (document_id, question, Jsonb(answer)),
        )


def admin_numbers() -> dict:
    with connect() as conn:
        return conn.execute(
            """SELECT (SELECT count(*) FROM documents WHERE token_hash IS NULL) AS policies,
                      (SELECT count(*) FROM users) AS users,
                      (SELECT count(*) FROM documents WHERE token_hash IS NOT NULL
                                                      AND expires_at > now()) AS open_uploads,
                      coalesce((SELECT count FROM usage WHERE day = current_date AND key = 'total'), 0)
                          AS questions_today"""
        ).fetchone()
