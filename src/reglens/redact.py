"""Remove Australian personal identifiers before text is logged or sent to a model.

Pattern-based, so it catches identifiers but not names. See docs/decisions.md.
"""

import re

_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("CARD", re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b")),
    ("PHONE", re.compile(r"(?<!\w)(?:\+61[ -]?|0)[2-478](?:[ -]?\d){8}\b")),
    ("MEDICARE", re.compile(r"\b[2-6]\d{3}[ -]?\d{5}[ -]?\d\b")),
    ("TFN", re.compile(r"\b\d{3}[ -]?\d{3}[ -]?\d{3}\b")),
]


def redact(text: str) -> str:
    for label, pattern in _PATTERNS:
        text = pattern.sub(f"[{label}]", text)
    return text
