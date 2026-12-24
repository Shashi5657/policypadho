"""Pages -> small pieces ("chunks"), each remembering its page and its clause heading.

A chunk never crosses a page, so its page number is always exact.
"""

import re
from collections import Counter
from dataclasses import dataclass

from .pdf_reader import Page

MAX_CHARS = 1200
EDGE_LINES = 10  # how far from the top or bottom of a page a repeated header or footer can be

# Main headings: "SECTION C. EXCLUSIONS", "Annexure B", "3.2 Joint Replacement", "1. Waiting Periods".
# "75 Lakhs" and "5 Open Heart Surgery" are table rows: a single number needs a dot after it.
HEADING = re.compile(
    r"^(?:(?i:section|part|clause|chapter|annexure)\s+[A-Z\d]{1,3}\b[.:\s-]*(?:[A-Z].*)?"
    r"|(?i:add[- ]?on|optional)\b.{0,12}\b(?i:covers?|benefits?)\s*:?"
    r"|\d{1,2}(?:\.\d{1,2})+\.?\s*[A-Z].*"
    r"|\d{1,2}\.\s*(?:[A-Z]|\d+[- ][Dd]ay).*)$"
)
# "B. Specific Exclusions" and "IV. Maturity Benefit". Many sentences and list items start the same way.
LETTER = re.compile(r"^([A-Z]|I{2,3}|IV|VI{1,3}|IX)\.\s+([A-Z].*)$")
SMALL_WORDS = {"and", "or", "of", "for", "the", "to", "in", "on", "with", "under", "by", "a", "applicable"}
# Lettered clauses inside a section: "o. Maternity: Code - Excl18". The title is optional.
LETTERED = re.compile(r"^([a-z])\.\s+(?:([A-Z\d][^:]{2,70}):)?")


NUMBER = re.compile(r"^\d{1,2}(?:\.\d{1,2})*")


@dataclass
class Chunk:
    page: int
    heading: str
    text: str


def is_heading(line: str) -> bool:
    # A long line, or one ending like a sentence or list item, is body text that happens to be numbered.
    if len(line) > 90 or line.endswith((".", ";", ",")):
        return False
    if match := LETTER.match(line):
        return _is_title(*match.groups())
    return bool(HEADING.match(line))


def _is_title(mark: str, title: str) -> bool:
    """In a title most words start with a capital: "Death Benefit", not "Expenses related to the..."."""
    words = title.split()
    if re.match(r"[A-Z]\.|No\.", title):  # "N. M. Joshi Marg" is an address, "S. No." a table
        return False
    lower = sum(word[0].islower() and word not in SMALL_WORDS for word in words)
    if len(mark) > 1:  # II, III, IV...: often a list of illnesses, so be strict
        return lower == 0 and len(words) > 1 and not title.endswith(":")
    return lower <= 1 or len(title) <= 32


def split_into_chunks(pages: list[Page]) -> list[Chunk]:
    chunks: list[Chunk] = []
    # All of these are carried to the next page: a clause often continues there.
    path = _HeadingPath()
    main = ""    # "SECTION C. EXCLUSIONS > 1. Waiting Periods"
    title = ""   # "1. Waiting Periods"
    sub = ""     # "b. Specified Disease/Procedure waiting period"
    letter = ""  # "b"

    for number, page_lines in _without_headers_and_footers(pages):
        lines: list[str] = []
        size = 0

        def flush() -> None:
            nonlocal lines, size
            text = "\n".join(lines).strip()
            # A heading with nothing under it is not useful on its own.
            if text and text != title:
                heading = f"{main} > {sub}" if main and sub else main or sub
                chunks.append(Chunk(page=number, heading=heading, text=text))
            lines, size = [], 0

        for line in page_lines:
            if is_heading(line):
                flush()
                title, main, sub, letter = line, path.enter(line), "", ""
            elif (match := LETTERED.match(line)) and _is_next(match[1], letter):
                letter = match[1]
                if match[2] or sub:
                    flush()
                sub = f"{letter}. {match[2]}" if match[2] else ""
            for piece in _wrap(line):
                if size + len(piece) > MAX_CHARS:
                    flush()
                lines.append(piece)
                size += len(piece) + 1
        flush()

    return chunks


class _HeadingPath:
    """Remembers where a heading sits, so that "Specific Exclusions" also says of what.

    Without this, an exclusion that applies only to an optional cover looks like it applies to
    the whole policy.
    """

    def __init__(self) -> None:
        self.section = ""
        self.numbered: dict[str, str] = {}  # "2" -> "2. Optional Covers"
        self.last: list[str] = []

    def enter(self, line: str) -> str:
        if number := NUMBER.match(line):
            parts = number[0].split(".")
            # The first "2." in a section is the real parent of 2.9; a later one is a small list.
            self.numbered.setdefault(number[0], line)
            parents = [".".join(parts[:n]) for n in range(1, len(parts))]
            self.last = [self.section, *(self.numbered[p] for p in parents if p in self.numbered), line]
            path = self.last
        elif LETTER.match(line) and not line.isupper():
            path = [*(self.last or [self.section]), line]  # "B. Specific Exclusions" inside 2.9
        else:
            # "SECTION C. EXCLUSIONS", or "E. WAITING PERIOD" in capitals: a new main section.
            self.section, self.numbered, self.last = line, {}, []
            path = [line]
        return " > ".join(part for part in path if part)


def _is_next(letter: str, previous: str) -> bool:
    """a, b, c... in order. This tells clause "i." (after h) from a nested roman "i." (after n)."""
    return letter == "a" if not previous else ord(letter) == ord(previous) + 1


def _without_headers_and_footers(pages: list[Page]) -> list[tuple[int, list[str]]]:
    """Remove lines that repeat at the edge of most pages: they are noise in every chunk."""
    cleaned = []
    for page in pages:
        lines = (re.sub(r"\s+", " ", raw).strip() for raw in page.text.split("\n"))
        cleaned.append((page.number, [line for line in lines if line]))
    if len(pages) < 4:
        return cleaned  # too few pages to know what repeats

    def key(line: str) -> str:
        # "Page 3 of 53" and "Page 4 of 53" are the same line, but clauses 1.3 and 1.4 are not.
        return line if is_heading(line) else re.sub(r"\d+", "#", line)

    def at_edge(index: int, total: int) -> bool:
        return index < EDGE_LINES or index >= total - EDGE_LINES

    seen = Counter()
    for _, lines in cleaned:
        seen.update({key(line) for i, line in enumerate(lines) if at_edge(i, len(lines))})
    repeated = {k for k, count in seen.items() if count > len(pages) / 2}

    return [
        (n, [ln for i, ln in enumerate(lines) if not (at_edge(i, len(lines)) and key(ln) in repeated)])
        for n, lines in cleaned
    ]


def _wrap(line: str) -> list[str]:
    """Cut a single very long line at spaces, so no chunk can exceed the limit."""
    pieces = []
    while len(line) > MAX_CHARS:
        cut = line.rfind(" ", 0, MAX_CHARS)
        cut = cut if cut > 0 else MAX_CHARS
        pieces.append(line[:cut])
        line = line[cut:].strip()
    return [*pieces, line]
