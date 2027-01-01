"""Split documents into citable chunks: one per numbered clause, or per page window."""

import re
from dataclasses import dataclass, field

from reglens.models import Chunk, Document

MAX_CHARS = 1500
_CLAUSE = re.compile(r"^\s*(\d{1,3})\.\s+(\S.*)$")
_HEADING = re.compile(r"^[A-Z][^.;:]{2,90}$")
_FOOTNOTE = re.compile(r"^(\d{1,2}) (\S.*)$")
_ATTACHMENT = re.compile(r"^Attachment(?: [A-Z])?(?: [\u2013-] .+)?$")
_FURNITURE = re.compile(
    r"^(?:Authorised Version F\d{4}L\d+ registered \S+"
    r"|(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r" \d{4}"
    r"|[A-Z]{3} \d{3} [\u2013-] \d+)$"
)


def _split_long(text: str) -> list[str]:
    """Break text over MAX_CHARS at line ends, then at spaces if a line is itself too long."""
    parts: list[str] = []
    current = ""
    for line in text.split("\n"):
        while len(line) > MAX_CHARS:
            cut = line.rfind(" ", 0, MAX_CHARS)
            cut = cut if cut > 0 else MAX_CHARS
            if current:
                parts.append(current)
                current = ""
            parts.append(line[:cut])
            line = line[cut:].lstrip()
        if current and len(current) + len(line) + 1 > MAX_CHARS:
            parts.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current.strip():
        parts.append(current)
    return parts


def _emit(doc: Document, label: str, key: str, heading: str, page: int, text: str) -> list[Chunk]:
    parts = _split_long(text.strip())
    return [
        Chunk(
            id=f"{doc.id}:{key}" + (f":{i}" if len(parts) > 1 else ""),
            doc_id=doc.id,
            doc_title=doc.title,
            version=doc.version,
            source_url=doc.source_url,
            clause=label,
            heading=heading,
            page=page,
            access_level=doc.access,
            content=part,
        )
        for i, part in enumerate(parts, 1)
    ]


def _marker(number: int) -> re.Pattern[str]:
    """A footnote number straight after a word or punctuation, as in "The Board4 of"."""
    return re.compile(rf"(?<=[A-Za-z.,;:)\u2019]) ?{number}(?=[\s.,;)]|$)")


@dataclass
class _Clause:
    label: str
    key: str
    heading: str
    page: int
    lines: list[str] = field(default_factory=list)
    last_page: int = 0
    notes: list[str] = field(default_factory=list)


def _split_footnotes(lines: list[str], expected: int) -> tuple[list[str], list[tuple[int, str]]]:
    """Separate the footnotes at the foot of a page from the body above them."""
    start = next(
        (i for i, ln in enumerate(lines) if (m := _FOOTNOTE.match(ln)) and int(m[1]) == expected),
        None,
    )
    if start is None:
        return lines, []
    notes: list[tuple[int, str]] = []
    for line in lines[start:]:
        match = _FOOTNOTE.match(line)
        if match and int(match.group(1)) == expected + len(notes):
            notes.append((int(match.group(1)), match.group(2)))
        else:
            number, text = notes[-1]
            notes[-1] = (number, f"{text}\n{line}")
    return lines[:start], notes


def chunk_numbered(doc: Document, pages: list[str]) -> list[Chunk]:
    """A clause starts only where the number is exactly one more than the last.

    That rejects page numbers and dates that merely look like clauses. Footnotes move to the
    end of the clause that refers to them, so a clause crossing a page stays continuous.
    """
    clauses: list[_Clause] = []
    expected, next_note = 1, 1
    heading = pending_heading = ""
    in_attachment = False

    for page_no, page in enumerate(pages, 1):
        cleaned = (re.sub(r"[ \t]+", " ", raw.lstrip("#")).strip() for raw in page.splitlines())
        kept = [line for line in cleaned if line and not _FURNITURE.match(line)]
        body, notes = _split_footnotes(kept, next_note)
        for line in body:
            match = None if in_attachment else _CLAUSE.match(line)
            if match and int(match.group(1)) == expected:
                if clauses and pending_heading and clauses[-1].lines[-1] == pending_heading:
                    clauses[-1].lines.pop()
                heading = pending_heading or heading
                pending_heading = ""
                clauses.append(_Clause(f"paragraph {expected}", f"p{expected}", heading, page_no))
                clauses[-1].lines.append(match.group(2))
                expected += 1
            elif clauses and _ATTACHMENT.match(line):
                in_attachment = True
                label = line.split(" \u2013 ")[0].split(" - ")[0]
                key = label.lower().replace(" ", "-")
                clauses.append(_Clause(label, key, line, page_no, [line]))
            else:
                # A heading only counts if the next clause follows straight after it.
                pending_heading = line if _HEADING.match(line) else ""
                if clauses:
                    clauses[-1].lines.append(line)
            if clauses:
                clauses[-1].last_page = page_no
        if not clauses:
            continue
        for number, text in notes:
            # PDFs of the standards print markers with no space; "paragraph 3" is not a marker.
            marker = re.compile(rf"(?<=[A-Za-z.,;:)\u2019]){number}(?!\d)")
            on_page = [c for c in clauses if c.page <= page_no <= c.last_page]
            owner = next((c for c in on_page if marker.search("\n".join(c.lines))), clauses[-1])
            # Left in place, the number breaks up sentences that an answer needs to quote.
            owner.lines = marker.sub("", "\n".join(owner.lines), count=1).split("\n")
            owner.notes.append(f"Footnote {number}: {text}")
            next_note = number + 1

    chunks: list[Chunk] = []
    for c in clauses:
        text = "\n".join([*c.lines, *c.notes])
        chunks.extend(_emit(doc, c.label, c.key, c.heading, c.page, text))
    return chunks


def _join_bare_numbers(lines: list[str], expected: int) -> list[str]:
    """Some PDFs print footnote numbers on their own line, once in the text and once below it.

    Rejoin the first to the word before it and the last to the note after it.
    """
    while True:
        at = [i for i, line in enumerate(lines) if line == str(expected)]
        if len(at) < 2 or at[0] == 0 or at[-1] + 1 >= len(lines):
            return lines
        first, last = at[0], at[-1]
        lines = [
            *lines[: first - 1],
            f"{lines[first - 1]} {expected}",
            *lines[first + 1 : last],
            f"{expected} {lines[last + 1]}",
            *lines[last + 2 :],
        ]
        expected += 1


def chunk_pages(doc: Document, pages: list[str]) -> list[Chunk]:
    chunks: list[Chunk] = []
    next_note = 1
    for page_no, page in enumerate(pages, 1):
        cleaned = (re.sub(r"[ \t]+", " ", line).strip() for line in page.splitlines())
        lines = _join_bare_numbers([line for line in cleaned if line], next_note)
        body, notes = _split_footnotes(lines, next_note)
        text = "\n".join(body)
        for number, note in notes:
            marked = _marker(number).sub("", text, count=1)
            if marked == text:  # no marker on this page, so this was not a footnote
                text = f"{text}\n{number} {note}"
                continue
            text = f"{marked}\nFootnote {number}: {note}"
            next_note = number + 1
        is_contents = text.count("....") > 3
        if len(text) >= 80 and not is_contents:
            chunks.extend(_emit(doc, f"PDF page {page_no}", f"pg{page_no}", "", page_no, text))
    return chunks


def chunk_document(doc: Document, pages: list[str]) -> list[Chunk]:
    return chunk_numbered(doc, pages) if doc.numbering == "numbered" else chunk_pages(doc, pages)
