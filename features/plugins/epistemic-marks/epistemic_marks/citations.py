"""The citation grammar: which tokens in a reply name a source.

A citation is a `path:line`, a URL, or a command. A token inside a fence,
a block quote or a quotation names nothing the writer claims to have read,
so it is skipped. A code span counts only where it holds one citation and
nothing else; the span's own text is then blanked, so a path inside a longer
span, such as a grep command, is no citation.
"""

import re
import shutil
from dataclasses import dataclass
from urllib.parse import urldefrag, urlsplit

from .scan import BLOCKQUOTE, INLINE_CODE, blank_quotations, fenced_line_numbers


@dataclass(frozen=True)
class PathCitation:
    """A file and the lines of it the writer cites; `1 <= start <= end` by construction."""

    token: str
    path: str  # with ~ and $HOME/ still unexpanded
    start: int
    end: int  # equal to `start` for a single line


@dataclass(frozen=True)
class UrlCitation:
    token: str
    url: str  # without its fragment, which is never sent and cannot be checked


@dataclass(frozen=True)
class CommandCitation:
    """A command with arguments whose program the PATH holds; it counts toward check 1 alone."""

    token: str
    program: str


@dataclass(frozen=True)
class BadRange:
    """A path cited at line 0, or at a range that ends before it starts."""

    token: str


Citation = PathCitation | UrlCitation | CommandCitation | BadRange

# An optional home or root or relative prefix, segments of word characters
# and `.@+-`, then a line as `:N`, `:N-M`, `:N:C` (the column is ignored) or
# `#LN`, `#LN-LM`. A token does not start inside a longer word or path, and
# does not continue into one.
PATH_LINE = re.compile(
    r"(?<![\w/.~:@$])"
    r"(?P<path>(?:~[\w.-]*/|\$HOME/|/|\.{1,2}/)?(?:[\w.@+-]+/)*[\w@+-][\w.@+-]*)"
    r"(?::(?P<start>\d+)(?:[-\u2013](?P<end>\d+))?(?::\d+)?"
    r"|#L(?P<lstart>\d+)(?:-L?(?P<lend>\d+))?)"
    r"(?![\w/])"
)

# Parentheses stay in the match so a title such as `p_(q)` survives; an
# unbalanced closing one is trimmed after.
URL = re.compile(r"https?://[^\s<>\[\]\"'`]+")
TRAILING = ".,;:!?*"

# Numbers and dots alone are an address or a version, never a file.
NUMERIC_PATH = re.compile(r"[\d.]+")

# RFC 2606 and RFC 6761 names, which hold no page to find.
RESERVED_HOSTS = ("example.com", "example.org", "example.net")
RESERVED_TLDS = ("example", "test", "invalid", "localhost")


def _trim_url(raw) -> str:
    while raw:
        if raw[-1] in TRAILING or (raw[-1] == ")" and raw.count(")") > raw.count("(")):
            raw = raw[:-1]
        else:
            break
    return raw


def _is_reserved(host) -> bool:
    return host.rsplit(".", 1)[-1] in RESERVED_TLDS or any(
        host == name or host.endswith(f".{name}") for name in RESERVED_HOSTS
    )


def _url_citation(raw) -> UrlCitation | None:
    token = _trim_url(raw)
    try:
        host = urlsplit(token).hostname
    except ValueError:
        return None
    if not host or _is_reserved(host.lower()):
        return None
    return UrlCitation(token, urldefrag(token).url)


def _path_citation(match) -> PathCitation | BadRange | None:
    path = match.group("path")
    if ("/" not in path and "." not in path[1:]) or NUMERIC_PATH.fullmatch(path):
        return None
    start = int(match.group("start") or match.group("lstart"))
    end = int(match.group("end") or match.group("lend") or start)
    token = match.group(0)
    if start < 1 or end < start:
        return BadRange(token)
    return PathCitation(token, path, start, end)


def _span_citation(inner, programs) -> Citation | None:
    """The citation a code span holds alone, trying a path, then a URL, then a command."""
    path = PATH_LINE.fullmatch(inner)
    if path:
        return _path_citation(path)
    if URL.fullmatch(inner):
        return _url_citation(inner)
    words = inner.split()
    if len(words) < 2:
        return None
    if words[0] not in programs:
        programs[words[0]] = shutil.which(words[0]) is not None
    return CommandCitation(inner, words[0]) if programs[words[0]] else None


def _spans(line, programs) -> tuple[list[tuple[int, Citation]], str]:
    """The citations the line's code spans hold, with their offsets, and the line with every span blanked."""
    found = []
    chars = list(line)
    for span in INLINE_CODE.finditer(line):
        citation = _span_citation(span.group(0).strip("`").strip(), programs)
        if citation:
            found.append((span.start(), citation))
        chars[span.start() : span.end()] = " " * (span.end() - span.start())
    return found, "".join(chars)


def _bare(prose) -> list[tuple[int, Citation]]:
    """The URLs, then the path-line tokens, in prose with its spans and quotations blanked."""
    found = []
    for match in URL.finditer(prose):
        citation = _url_citation(match.group(0))
        if citation:
            found.append((match.start(), citation))
    rest = URL.sub(lambda match: " " * len(match.group(0)), prose)
    for match in PATH_LINE.finditer(rest):
        citation = _path_citation(match)
        if citation:
            found.append((match.start(), citation))
    return found


def extract(text) -> list[Citation]:
    """Every citation in the prose of `text`, in the order written."""
    lines = text.splitlines()
    fenced = fenced_line_numbers(lines)
    programs: dict[str, bool] = {}
    found: list[list[tuple[int, Citation]]] = []
    prose = []
    for number, line in enumerate(lines):
        if number in fenced or BLOCKQUOTE.match(line) or not line.strip():
            found.append([])
            prose.append("")
            continue
        cites, blanked = _spans(line, programs)
        found.append(cites)
        prose.append(blanked)
    for cites, quotes_blanked in zip(found, blank_quotations(prose), strict=True):
        cites.extend(_bare(quotes_blanked))
    return [citation for cites in found for _, citation in sorted(cites, key=lambda pair: pair[0])]


def extract_line(line) -> list[Citation]:
    """Every citation in one prose line."""
    return extract(line)
