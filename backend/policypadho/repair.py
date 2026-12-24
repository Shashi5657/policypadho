"""Repairs words in which a PDF does not say which letters it shows, such as "speci\ufffded".

Some PDFs draw two letters as one sign ("fi", "ry") without naming them. Reading the file then gives
a broken sign, and neither the search nor the AI would recognise the word.
"""

import re

from .embeddings import known_words
from .pdf_reader import Page

BROKEN = "\ufffd\x01-\x08\x0b\x0c\x0e-\x1f"
WORD = re.compile(rf"[^\W\d_]*(?:[{BROKEN}][^\W\d_]*)+")
JOINED_LETTERS = ["fi", "fl", "ff", "ffi", "ffl", "ry", "ft", "tt", "ti", "tf", "rt", "ty", "fy"]
LINE_BREAK = "\x02"  # the PDF reader's sign for a hyphen at the end of a line
CUT_WORD = re.compile(rf"(?<=[A-Z]){LINE_BREAK}(?=[A-Z])|(?<=[a-z]){LINE_BREAK}(?=[a-z])")
# Needed in policies, but too rare for the model's own list.
MORE_WORDS = {"beneficiary", "fulfil", "fulfilment", "satisfies", "refill", "reflux", "fistula", "fissure",
              "ombudsman"}


def repair_words(pages: list[Page]) -> list[Page]:
    texts = [page.text for page in pages]
    if not any(WORD.search(text) for text in texts):
        return pages
    seen = {w for text in texts for w in re.findall(r"[^\W\d_]{3,}", WORD.sub(" ", text).lower())}
    words = seen | known_words() | MORE_WORDS
    return [Page(p.number, WORD.sub(lambda match: _repair(match[0], words), p.text)) for p in pages]


def _repair(broken: str, words: set[str]) -> str:
    signs = set(re.findall(f"[{BROKEN}]", broken))
    if len(signs) == 1:  # the same sign always stands for the same letters
        sign = signs.pop()
        # "Ombuds-man" at the end of a line is one word. Any other sign stands for real letters.
        options = [CUT_WORD.sub("", broken)] if CUT_WORD.search(broken) else []
        for word in options + [broken.replace(sign, letters) for letters in JOINED_LETTERS]:
            # Without the ending too: "benefits" may be missing from the list while "benefit" is in it.
            if any(w in words for w in (word.lower(), re.sub(r"(?:s|ed|ly|ing)$", "", word.lower()))):
                return word
    # Not recognised: keep it readable, but never invent a word.
    return re.sub(f"[{BROKEN}]", lambda m: "-" if m[0] == LINE_BREAK else "\ufffd", broken)
