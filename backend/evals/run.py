"""Ask questions with known answers and count how many come back right. Uses the real AI.

    uv run python evals/run.py evals/sample_policy.json
    uv run python evals/run.py evals/sample_policy.json knee father   # only questions with these words
"""

import json
import logging
import sys
import time
from pathlib import Path

from policypadho import store
from policypadho.answers import Answer, Point, stream_answer
from policypadho.errors import LLMError, LLMLimitError
from policypadho.llm import default_llm


def ask_with_patience(document_id, question):
    for attempt in range(3):
        try:
            # The same path as the website: the last event is the complete answer.
            *_, last = stream_answer(document_id, question, default_llm())
            answer = Answer(**last["answer"])
            answer.points = [Point(**p) for p in answer.points]
            return answer
        except LLMLimitError:
            if attempt == 2:
                raise
            time.sleep(20)  # the free plan limits tokens per minute


def problems(case, answer) -> list[str]:
    found = []
    if answer.status not in case["status"]:
        found.append(f"status {answer.status}, expected {' or '.join(case['status'])}")
    cited = {p.page for p in answer.points}
    # A list inside the list means "any one of these": some facts are on two pages.
    missing = [p for p in case["pages"] if not cited & set(p if isinstance(p, list) else [p])]
    if missing:
        found.append(f"missing page {missing}; cited {sorted(cited)}")
    text = " ".join([answer.summary, *(p.text for p in answer.points)])
    found += [f"missing '{w}'" for w in case["words"] if w not in text]
    found += [f"said '{w}'" for w in case.get("forbidden", []) if w in text.lower()]
    if answer.removed_points:
        found.append(f"{answer.removed_points} unproven point(s) removed")
    return found


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    cases = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    document_id = next(p["id"] for p in store.list_policies() if p["title"] == cases["policy"])
    logging.basicConfig(format="      ~ %(message)s", stream=sys.stdout)
    logging.getLogger("policypadho.answers").setLevel(logging.DEBUG)  # shows removed quotes
    only = [w.lower() for w in sys.argv[2:]]
    questions = [q for q in cases["questions"] if not only or any(w in q["question"].lower() for w in only)]
    passed = 0
    for case in questions:
        try:
            answer = ask_with_patience(document_id, case["question"])
            wrong = problems(case, answer)
            lines = [f"[{p.page}] {p.text}" for p in answer.points]
            summary = "\n      ".join([answer.summary, *lines])
        except LLMError as error:
            wrong, summary = [str(error)], "-"
        passed += not wrong
        print(f"{'PASS' if not wrong else 'FAIL'}  {case['question']}\n      {summary}", flush=True)
        for w in wrong:
            print(f"      ! {w}", flush=True)
    print(f"\n{passed} of {len(questions)} passed")


if __name__ == "__main__":
    main()
