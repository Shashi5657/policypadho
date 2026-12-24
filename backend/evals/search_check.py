"""Does the search find the right pages and clauses? Free and fast: no AI is used.

    uv run python evals/search_check.py evals/optima_secure.json
"""

import json
import sys
from pathlib import Path

from policypadho import store
from policypadho.search import find_relevant


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    cases = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    ids = {p["title"]: p["id"] for p in store.list_policies()}
    questions = [q for q in cases["questions"] if q["pages"]]
    passed = 0
    for q in questions:
        title = q.get("policy") or cases["policy"]  # one policy for the file, or one for each question
        found = find_relevant(ids[title], q["question"])
        pages = {c.page for c in found}
        missing = [f"page {p}" for p in q["pages"] if not pages & set(p if isinstance(p, list) else [p])]
        # The right page is not enough: a page has many clauses. So look for its words too.
        text = " ".join(" ".join(c.text for c in found).split())
        missing += [f"'{words}'" for words in q.get("clauses", []) if words not in text]
        passed += not missing
        print(f"{'FAIL' if missing else 'PASS'}  {title}: {q['question']}")
        for m in missing:
            print(f"      ! missing {m}; found pages {sorted(pages)}")
    print(f"\nRight text found for {passed} of {len(questions)}")


if __name__ == "__main__":
    main()
