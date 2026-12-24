"""Terminal commands, to use the core before the web page exists."""

import argparse
import sys
from dataclasses import asdict
from pathlib import Path

import psycopg

from . import accounts, library, store
from .answers import answer_question
from .errors import UserFacingError
from .ingest import ingest_pdf
from .llm import default_llm


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # so the rupee sign prints on Windows
    parser = argparse.ArgumentParser(prog="policypadho")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a listed policy from a PDF")
    add.add_argument("pdf", type=Path)
    add.add_argument("--insurer", required=True)
    add.add_argument("--title", required=True)
    add.add_argument("--source-url", help="official page of this PDF")

    commands.add_parser("list", help="show the listed policies")

    ask = commands.add_parser("ask", help="ask a question about a listed policy")
    ask.add_argument("policy", help="part of the policy title, e.g. optima")
    ask.add_argument("question")

    ready = commands.add_parser("ready", help="save the checked answer to a common question")
    ready.add_argument("policy")
    ready.add_argument("question")

    admin = commands.add_parser("make-admin", help="give an existing account access to /admin")
    admin.add_argument("email")

    args = parser.parse_args()
    try:
        store.create_tables()
        {
            "add": _add, "list": _list, "ask": _ask, "ready": _ready, "make-admin": _make_admin
        }[args.command](args)
    except UserFacingError as error:
        sys.exit(f"Error: {error}")
    except psycopg.OperationalError:
        sys.exit("Error: the database is not reachable. Start it with: docker compose up -d --wait")


def _add(args) -> None:
    if not args.pdf.is_file():
        sys.exit(f"Error: file not found: {args.pdf}")
    ingest_pdf(
        args.pdf.read_bytes(), title=args.title, insurer=args.insurer,
        source_url=args.source_url, llm=default_llm(),
    )
    print(f"Added {args.insurer} - {args.title}")


def _list(_args) -> None:
    policies = store.list_policies()
    for p in policies:
        print(f"{p['insurer']} - {p['title']} ({p['category']}, {p['page_count']} pages)")
    if not policies:
        print("No policies yet. Add one with: uv run policypadho add ...")


def _find(name: str):
    matches = [p for p in store.list_policies() if name.lower() in p["title"].lower()]
    if len(matches) != 1:
        sys.exit(f"Error: {len(matches)} policies match '{name}'. See: uv run policypadho list")
    return matches[0]["id"]


def _make_admin(args) -> None:
    if not accounts.make_admin(args.email):
        sys.exit("Error: no account has this email. Sign up on the website first.")
    print("Done. Open /admin on the website.")


def _ready(args) -> None:
    document_id = _find(args.policy)
    answer = answer_question(document_id, args.question, default_llm())
    _show(answer)
    if answer.status not in ("answered", "not_found") or answer.removed_points:
        sys.exit("Not saved: the answer was not fully confirmed.")
    if input("Is this correct? Check the pages, then type yes to save: ").strip().lower() == "yes":
        library.save_ready_answer(document_id, args.question, asdict(answer))
        print("Saved.")


def _ask(args) -> None:
    _show(answer_question(_find(args.policy), args.question, default_llm()))


def _show(answer) -> None:
    print(f"\n{answer.summary}\n")
    for point in answer.points:
        print(f"[{point.kind.replace('_', ' ')}] {point.text}")
        print(f"    Page {point.page}, {point.clause or 'no heading'}")
        print(f'    "{point.quote}"\n')
    if answer.removed_points:
        print(f"({answer.removed_points} point(s) removed: the quote was not in the policy)\n")
    print(answer.disclaimer)
