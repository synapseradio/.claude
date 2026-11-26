"""Matching a reply line to the sent-back line it answers.

A line a block sent back for its source mark is answered by the reply line
that holds at least THRESHOLD of its word bigrams. Containment, the share of
the original's bigrams the candidate holds, keeps a claim that the writer
folded into a longer line or hedged, where a symmetric ratio drops it.
"""

import re

from .citations import extract_line
from .marks import MARKS

THRESHOLD = 0.5

WORD = re.compile(r"[^\W_]+")


def _words(line) -> list[str]:
    """The line's words, lowercased, without marks, citation tokens, code ticks or emphasis."""
    cleaned = line
    for mark in MARKS:
        cleaned = cleaned.replace(mark, " ")
    for citation in extract_line(line):
        cleaned = cleaned.replace(citation.token, " ")
    return WORD.findall(cleaned.lower())


def _grams(words, size) -> set[tuple[str, ...]]:
    return {tuple(words[start : start + size]) for start in range(len(words) - size + 1)}


def _containment(original, candidate) -> float:
    """The share of `original`'s grams `candidate` holds, over bigrams, or words for a one-word original."""
    size = 2 if len(original) > 1 else 1
    wanted = _grams(original, size)
    if not wanted:
        return 0.0
    return len(wanted & _grams(candidate, size)) / len(wanted)


def containment(original, candidate) -> float:
    """The share of `original`'s word bigrams that `candidate` holds."""
    return _containment(_words(original), _words(candidate))


def _carries_source(line, cited) -> bool:
    """Whether the line still holds a mark or now names a source."""
    return any(mark in line for mark in MARKS) or line in cited or bool(extract_line(line))


def unanswered(sent, reply_lines, cited=frozenset()) -> dict[str, list[str]]:
    """Per source mark, the reply lines that answer a sent-back line and carry neither mark nor citation.

    `cited` holds the reply lines that name a source once the whole reply is
    read, which a line alone cannot show: a bare `:17` cites the file an
    earlier line named. A sent-back line no reply line reaches THRESHOLD
    against was cut, and passes.
    """
    candidates = [(line, _words(line)) for line in reply_lines]
    bare: dict[str, list[str]] = {}
    for mark, lines in sent.items():
        for original in lines:
            words = _words(original)
            best, score = None, 0.0
            for line, candidate in candidates:
                matched = _containment(words, candidate)
                if matched > score:
                    best, score = line, matched
            if best is not None and score >= THRESHOLD and not _carries_source(best, cited):
                kept = bare.setdefault(mark, [])
                if best not in kept:
                    kept.append(best)
    return bare
