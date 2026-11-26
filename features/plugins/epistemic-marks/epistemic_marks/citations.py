"""The citation grammar: which tokens in a reply name a source.

A citation is a `path:line`, a URL, or a command. A line reference with no
path before it, such as `:17`, cites the file the text names most recently
before it. A token inside a fence, a block quote or a quotation names
nothing the writer claims to have read, so it is skipped. A code span counts
only where it holds one citation and nothing else; the span's own text is
then blanked, so a path inside a longer span, such as a grep command, is no
citation.
"""

import re
import shutil
from dataclasses import dataclass
from urllib.parse import urldefrag, urlsplit

from .scan import BLOCKQUOTE, INLINE_CODE, blank_quotations, claim_text, fenced_line_numbers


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


@dataclass(frozen=True)
class _Anchor:
    """A path-like token, which a later bare line reference cites."""

    path: str


@dataclass(frozen=True)
class _BareLine:
    """A line reference written without its path, resolved against the nearest anchor before it."""

    written: str
    start: int
    end: int


_Event = Citation | _Anchor | _BareLine

# An optional home or root or relative prefix, then segments of word
# characters and `.@+-`.
_PATH = r"(?P<path>(?:~[\w.-]*/|\$HOME/|/|\.{1,2}/)?(?:[\w.@+-]+/)*[\w@+-][\w.@+-]*)"
# A line as `:N`, `:N-M`, `:N:C` (the column is ignored) or `#LN`, `#LN-LM`.
_LINE = (
    r"(?::(?P<start>\d+)(?:[-\u2013](?P<end>\d+))?(?::\d+)?|#L(?P<lstart>\d+)(?:-L?(?P<lend>\d+))?)"
)
# A token does not start inside a longer word or path, and does not continue
# into one. A bare line does not follow a word character, so `12:30` is a time.
_BEFORE = r"(?<![\w/.~:@$])"
_AFTER = r"(?![\w/])"

PATH_LINE = re.compile(_BEFORE + _PATH + _LINE + _AFTER)
PATH_ONLY = re.compile(_BEFORE + _PATH + _AFTER)
BARE_LINE = re.compile(_BEFORE + _LINE + _AFTER)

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


def _is_pathlike(path) -> bool:
    return ("/" in path or "." in path[1:]) and not NUMERIC_PATH.fullmatch(path)


def _is_anchor(path) -> bool:
    """Whether a path written without a line names the file later bare lines cite.

    A name with no directory, such as `helpers.js` or `Node.js`, is as
    often a mention of a library or a file elsewhere, so it leaves the
    anchor in place.
    """
    return "/" in path and _is_pathlike(path)


def _line_range(match) -> tuple[int, int]:
    start = int(match.group("start") or match.group("lstart"))
    return start, int(match.group("end") or match.group("lend") or start)


def _path_citation(match) -> PathCitation | BadRange | None:
    path = match.group("path")
    if not _is_pathlike(path):
        return None
    start, end = _line_range(match)
    token = match.group(0)
    if start < 1 or end < start:
        return BadRange(token)
    return PathCitation(token, path, start, end)


def _bare_line(match) -> _BareLine:
    start, end = _line_range(match)
    return _BareLine(match.group(0), start, end)


def _resolve(ref, path) -> PathCitation | BadRange:
    """The citation of `path` that a bare line reference makes; its token names the path too."""
    token = f"{path}{ref.written}"
    if ref.start < 1 or ref.end < ref.start:
        return BadRange(token)
    return PathCitation(token, path, ref.start, ref.end)


def _blank(match) -> str:
    return " " * len(match.group(0))


def _span_events(inner, programs) -> list[_Event]:
    """What a code span holds alone: a path with a line, a bare line, a path, a URL, or a command."""
    path = PATH_LINE.fullmatch(inner)
    if path:
        citation = _path_citation(path)
        return [citation, _Anchor(path.group("path"))] if citation else []
    bare = BARE_LINE.fullmatch(inner)
    if bare:
        return [_bare_line(bare)]
    if PATH_ONLY.fullmatch(inner):
        return [_Anchor(inner)] if _is_anchor(inner) else []
    if URL.fullmatch(inner):
        return [citation] if (citation := _url_citation(inner)) else []
    words = inner.split()
    if len(words) < 2:
        return []
    if words[0] not in programs:
        programs[words[0]] = shutil.which(words[0]) is not None
    return [CommandCitation(inner, words[0])] if programs[words[0]] else []


def _spans(line, programs) -> tuple[list[tuple[int, _Event]], str]:
    """The events the line's code spans hold, with their offsets, and the line with every span blanked."""
    found = []
    chars = list(line)
    for span in INLINE_CODE.finditer(line):
        found.extend(
            (span.start(), event)
            for event in _span_events(span.group(0).strip("`").strip(), programs)
        )
        chars[span.start() : span.end()] = " " * (span.end() - span.start())
    return found, "".join(chars)


def _bare(prose) -> list[tuple[int, _Event]]:
    """The URLs, the path-line tokens, the bare paths and the bare line references in prose with its spans and quotations blanked."""
    found: list[tuple[int, _Event]] = []
    for match in URL.finditer(prose):
        citation = _url_citation(match.group(0))
        if citation:
            found.append((match.start(), citation))
    rest = URL.sub(_blank, prose)
    for match in PATH_LINE.finditer(rest):
        citation = _path_citation(match)
        if citation:
            found.append((match.start(), citation))
            found.append((match.start(), _Anchor(match.group("path"))))
    rest = PATH_LINE.sub(_blank, rest)
    for match in PATH_ONLY.finditer(rest):
        path = match.group("path").rstrip(".")
        if _is_anchor(path):
            found.append((match.start(), _Anchor(path)))
    found.extend((match.start(), _bare_line(match)) for match in BARE_LINE.finditer(rest))
    return found


def _read(text) -> list[list[Citation]]:
    """The citations on each line of `text`, with each bare line reference resolved against the anchor before it."""
    lines = text.splitlines()
    fenced = fenced_line_numbers(lines)
    programs: dict[str, bool] = {}
    found: list[list[tuple[int, _Event]]] = []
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
    anchor = None
    resolved = []
    for events in found:
        cited: list[Citation] = []
        for _, event in sorted(events, key=lambda pair: pair[0]):
            if isinstance(event, _Anchor):
                anchor = event.path
            elif isinstance(event, _BareLine):
                if anchor:
                    cited.append(_resolve(event, anchor))
            else:
                cited.append(event)
        resolved.append(cited)
    return resolved


def extract(text) -> list[Citation]:
    """Every citation in the prose of `text`, in the order written."""
    return [citation for cited in _read(text) for citation in cited]


def cited_lines(text) -> frozenset[str]:
    """The lines of `text`, as `claim_text` writes them, that hold a citation, a bare line reference included."""
    return frozenset(
        claim_text(line)
        for line, cited in zip(text.splitlines(), _read(text), strict=True)
        if cited
    )


def extract_line(line) -> list[Citation]:
    """Every citation in one prose line."""
    return extract(line)
