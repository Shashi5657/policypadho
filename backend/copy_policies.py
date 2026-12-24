"""Copies the listed policies from the database on this computer to the online one.

    uv run python copy_policies.py

Put the address of the online database in backend/.env as ONLINE_DATABASE_URL. Accounts, limits and
private uploads are not copied. Running it again updates the policies that are already there.
"""

import os
import sys

import psycopg
from pgvector.psycopg import register_vector

from policypadho.settings import DATABASE_URL
from policypadho.store import SCHEMA

LISTED = "SELECT id FROM documents WHERE token_hash IS NULL"
TABLES = {
    "documents": ("id, title, insurer, category, source_url, page_count, uin", "token_hash IS NULL"),
    "policy_files": ("document_id, pdf", f"document_id IN ({LISTED})"),
    "chunks": ("document_id, position, page, heading, text, embedding", f"document_id IN ({LISTED})"),
    "ready_answers": ("document_id, question, answer::text", f"document_id IN ({LISTED})"),
    "insurers": ("name, website, helpline, email", "true"),
}


def main() -> None:
    online_url = os.getenv("ONLINE_DATABASE_URL")
    if not online_url:
        sys.exit("Error: add ONLINE_DATABASE_URL to backend/.env first.")
    with psycopg.connect(DATABASE_URL) as local, psycopg.connect(online_url, prepare_threshold=None) as online:
        online.execute(SCHEMA.read_text(encoding="utf-8"))
        register_vector(local)
        register_vector(online)
        policies = [row[0] for row in local.execute(LISTED).fetchall()]
        for table, (columns, which) in TABLES.items():
            rows = local.execute(f"SELECT {columns} FROM {table} WHERE {which}").fetchall()
            if "document_id" in columns:  # replace the old pieces, files and answers of these policies
                online.execute(f"DELETE FROM {table} WHERE document_id = ANY(%s)", (policies,))
            names = columns.replace("::text", "")
            values = ", ".join("%s::jsonb" if c.endswith("::text") else "%s" for c in columns.split(", "))
            update = ""
            if table in ("documents", "insurers"):
                # Updated, not deleted: visitors' favourites belong to a document.
                key, *others = columns.split(", ")
                changes = ", ".join(f"{c} = excluded.{c}" for c in others)
                update = f" ON CONFLICT ({key}) DO UPDATE SET {changes}"
            with online.cursor() as cursor:
                cursor.executemany(f"INSERT INTO {table} ({names}) VALUES ({values}){update}", rows)
            print(f"{table}: {len(rows)} copied")


if __name__ == "__main__":
    main()
