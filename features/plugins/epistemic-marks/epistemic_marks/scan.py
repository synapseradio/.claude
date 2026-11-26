"""Reading a transcript and finding the marked lines in it."""

import contextlib
import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from .ledger import prepare, state_dir
from .marks import MARK_NAMES, MARKS

SCAN_STATE_SUFFIX = ".scan-offset.json"

# A code span (https://spec.commonmark.org/0.31.2/#code-spans): a run of
# backticks, then text, then the next run of exactly as many. Runs of any
# other length inside the text are part of it. Pairs within one line.
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")

# What blanked text is filled with, so an offset into the raw line survives.
BLANK = "\x00"
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
BLOCKQUOTE = re.compile(r"^ {0,3}>")

# A quotation. Double quotes may run across the line ends of one paragraph,
# since prose wraps; a single quote also writes an apostrophe, so it pairs
# only within its line.
QUOTED = re.compile(
    r'"[^"]{0,600}"'
    r"|“[^”]{0,600}”"
    r"|\u2018[^\u2019\n]*\u2019"
    r"|(?<!\w)'[^'\n]*'(?!\w)"
)
NOT_A_LINE_END = re.compile(r"[^\n]")

LEADING_MARKERS = re.compile(r"^(?:[-*+]\s+)+")


def claim_text(line) -> str:
    """The line trimmed, without the list markers it opens on.

    A flagged line is identified by this text, so a line copied back under an
    extra bullet names the same line.
    """
    return LEADING_MARKERS.sub("", line.strip())


def text_blocks(message) -> list[str]:
    content = message.get("content")
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        return [
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        ]
    return []


def is_real_user_entry(entry) -> bool:
    # Tool results reach the transcript as user entries too, carrying
    # tool_result blocks where a typed turn carries text. Stop hook feedback
    # and loaded skill text arrive as user text flagged isMeta, inside the
    # turn they continue.
    if entry.get("type") != "user" or entry.get("isMeta"):
        return False
    content = entry.get("message", {}).get("content")
    if isinstance(content, str):
        return True
    if isinstance(content, list):
        return any(isinstance(block, dict) and block.get("type") == "text" for block in content)
    return False


def _turn_state_path(directory, transcript_path) -> Path:
    """Where this transcript's turn-boundary offset lives, one file per file scanned."""
    resolved = str(Path(transcript_path).resolve())
    digest = hashlib.sha256(resolved.encode("utf-8")).hexdigest()
    return directory / f"{digest}{SCAN_STATE_SUFFIX}"


def _load_turn_start(path) -> int:
    try:
        data = json.loads(path.read_text())
    except OSError, ValueError:
        return 0
    offset = data.get("turn_start_offset") if isinstance(data, dict) else None
    return offset if isinstance(offset, int) and offset >= 0 else 0


def _save_turn_start(path, offset) -> None:
    # A state directory that cannot be written costs a rescan, never a
    # verification pass, so the failure is swallowed on purpose.
    with contextlib.suppress(OSError):
        path.write_text(json.dumps({"turn_start_offset": offset}))


def last_turn_text(transcript_path) -> list[str]:
    """Assistant text blocks since the most recent real user message."""
    return [
        text
        for entry in last_turn_entries(transcript_path)
        if entry.get("type") == "assistant"
        for text in text_blocks(entry.get("message", {}))
    ]


def last_turn_entries(transcript_path) -> list[dict]:
    """The assistant entries and tool results since the most recent real user message, in order.

    Rescans only the bytes written since the transcript's last confirmed
    turn boundary, not the whole file. That boundary is a byte offset
    persisted in the per-session state directory, holding one integer and
    no conversation text.
    """
    try:
        size = os.path.getsize(transcript_path)
    except OSError:
        return []

    directory = state_dir()
    state_path = _turn_state_path(directory, transcript_path) if prepare(directory) else None
    start = _load_turn_start(state_path) if state_path else 0
    if start > size:
        start = 0  # the file shrank or was replaced; the old boundary is stale

    turn = []
    boundary = start
    try:
        with open(transcript_path, "rb") as f:
            f.seek(start)
            position = start
            for raw_line in f:
                position += len(raw_line)
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if is_real_user_entry(entry):
                    turn = []
                    boundary = position
                elif entry.get("type") in {"assistant", "user"}:
                    turn.append(entry)
    except OSError:
        return []

    if state_path is not None and boundary != start:
        _save_turn_start(state_path, boundary)
    return turn


def fenced_line_numbers(lines) -> set[int]:
    """Indices of the lines inside a fence that closes."""
    fenced = set()
    opened_at = None
    opener = ""
    for number, line in enumerate(lines):
        match = FENCE.match(line)
        if not match:
            continue
        run, rest = match.group(1), match.group(2)
        if opened_at is None:
            if run.startswith("`") and "`" in rest:
                continue
            opened_at, opener = number, run
        elif run[0] == opener[0] and len(run) >= len(opener) and not rest.strip():
            fenced.update(range(opened_at, number + 1))
            opened_at = None
    return fenced


def _span_token(span) -> str:
    """The mark a code span holds alone, or nothing where it holds anything else.

    Backticks and spaces around the mark are dropped, so a double-backtick
    span can show a single-backtick mark.
    """
    token = span.strip("` ")
    return token if token in MARKS else ""


def names_in_words(line, mark) -> bool:
    """Whether the line calls the mark by the name the vocabulary gives it.

    The discriminator comes from MARK_NAMES rather than from a list kept
    here, so a renamed mark renames what a mention has to say.
    """
    return MARK_NAMES[mark].lower() in line.lower()


def _mention_forms(mark) -> tuple[re.Pattern[str], re.Pattern[str]]:
    """How a glyph is written, outside a code span, on a line that only names it.

    In quotes of its own, or straight after its own name. Both read as
    pointing at the mark.
    """
    glyph = re.escape(mark)
    name = re.escape(MARK_NAMES[mark])
    return (
        re.compile(rf"""["“'\u2018](?P<glyph>{glyph})["”'\u2019]"""),
        re.compile(rf"{name}[\s,:;(—\u2013-]{{0,3}}(?P<glyph>{glyph})", re.IGNORECASE),
    )


MENTION_FORMS = {mark: _mention_forms(mark) for mark in MARKS}


def _read_line(line) -> tuple[str, set[str]]:
    """The line's claiming prose, and the marks the line only mentions.

    The prose is the line with its inline code and its mentioned glyphs
    blanked at equal length, so an offset into one is an offset into the
    other. A code span never claims, and one holding a mark alone makes
    the line mention that mark. Outside code, a glyph drops out only where
    the same line calls that mark by name and writes the glyph in quotes of
    its own or straight after the name, which reads as documenting the mark
    rather than claiming under it.
    """
    named = {mark for mark in MARKS if names_in_words(line, mark)}
    mentioned = set()
    chars = list(line)

    def blank(start, end) -> None:
        chars[start:end] = BLANK * (end - start)

    for span in INLINE_CODE.finditer(line):
        token = _span_token(span.group(0))
        if token:
            mentioned.add(token)
        blank(*span.span())
    outside_code = "".join(chars)
    for mark in named:
        for form in MENTION_FORMS[mark]:
            for match in form.finditer(outside_code):
                mentioned.add(mark)
                blank(*match.span("glyph"))
    return "".join(chars), mentioned


def _blank_quotation(match: re.Match[str]) -> str:
    """The quotation blanked at equal length, unless it holds a mark alone.

    Quotes around a bare mark leave it a claim.
    """
    quoted = match.group(0)
    if quoted[1:-1].strip() in MARKS:
        return quoted
    return NOT_A_LINE_END.sub(BLANK, quoted)


def blank_quotations(prose) -> list[str]:
    """The lines with each quotation blanked at equal length, found across the wrapped lines of one paragraph.

    A paragraph is a run of lines that hold anything; a blank line ends it.
    """
    blanked = list(prose)
    number = 0
    while number < len(blanked):
        end = number
        while end < len(blanked) and blanked[end]:
            end += 1
        if end > number:
            paragraph = QUOTED.sub(_blank_quotation, "\n".join(blanked[number:end]))
            blanked[number:end] = paragraph.split("\n")
        number = end + 1
    return blanked


def claim_lines(lines) -> list[tuple[str, set[str]]]:
    """Per line, the prose a claim can sit in and the marks the line only mentions.

    The prose is the line with its code spans, its mentioned glyphs and
    its quotations blanked at equal length. A fenced line, a block-quoted
    line and a blank line hold no claim and come back empty: fenced text
    is code, and quotation is the form kept for someone else's words. A
    quotation is found across the wrapped lines of one paragraph.
    """
    fenced = fenced_line_numbers(lines)
    read = [
        ("", set())
        if number in fenced or BLOCKQUOTE.match(line) or not line.strip()
        else _read_line(line)
        for number, line in enumerate(lines)
    ]
    prose = blank_quotations([text for text, _ in read])
    return [(text, mentioned) for text, (_, mentioned) in zip(prose, read, strict=True)]


def marked_lines(blocks) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Lines claiming under a mark and lines merely naming one, each keyed by mark.

    Both mappings skip fenced code, block quotes and quotations. A line
    reaches the second by naming a mark in words and writing its glyph as a
    mention on the same line; it holds no claim under that mark, and is
    returned apart so the exemption stays visible. One line can reach both mappings, by documenting one mark and
    claiming under another.
    """
    lines = [line for block in blocks for line in block.splitlines()]
    found = {mark: [] for mark in MARKS}
    named = {mark: [] for mark in MARKS}
    for line, (prose, mentioned) in zip(lines, claim_lines(lines), strict=True):
        stripped = claim_text(line)
        for mark in MARKS:
            if mark in prose and stripped not in found[mark]:
                found[mark].append(stripped)
        for mark in mentioned:
            if stripped not in named[mark]:
                named[mark].append(stripped)
    return (
        {mark: hits for mark, hits in found.items() if hits},
        {mark: hits for mark, hits in named.items() if hits},
    )


def prose_lines(text) -> list[str]:
    """The lines of `text` that can hold a claim: not fenced, not block-quoted, not blank."""
    lines = text.splitlines()
    fenced = fenced_line_numbers(lines)
    return [
        claim_text(line)
        for number, line in enumerate(lines)
        if number not in fenced and not BLOCKQUOTE.match(line) and line.strip()
    ]


@dataclass(frozen=True)
class Draft:
    """A message the model wrote earlier in the turn, and where the transcript holds it."""

    text: str
    entry: str | None


def turn_drafts(entries) -> list[Draft]:
    """The assistant text blocks of the turn, and each SubagentHandback report, in order.

    A report a handback denied reaches the transcript as the `message` of
    its tool call, so it counts as the draft the next call answers.
    """
    drafts = []
    for entry in entries:
        if entry.get("type") != "assistant":
            continue
        message = entry.get("message", {})
        identity = entry.get("uuid") if isinstance(entry.get("uuid"), str) else None
        drafts.extend(Draft(text, identity) for text in text_blocks(message))
        content = message.get("content")
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict) or block.get("name") != "SubagentHandback":
                continue
            report = (
                block.get("input", {}).get("message")
                if isinstance(block.get("input"), dict)
                else None
            )
            if isinstance(report, str):
                drafts.append(Draft(report, identity))
    return drafts


def batch_transcript(payload) -> str:
    """The transcript holding text the agent this batch belongs to wrote.

    A subagent's turns go to `<session transcript stem>/subagents/agent-<id>.jsonl`,
    with a workflow agent's file one level deeper, and reach the session
    transcript never.
    """
    session = payload.get("transcript_path", "")
    agent = payload.get("agent_id")
    if not agent:
        return session
    if not session:
        return ""
    stem = session[: -len(".jsonl")] if session.endswith(".jsonl") else session
    try:
        for found in sorted(Path(stem, "subagents").rglob(f"agent-{agent}.jsonl")):
            return str(found)
    except OSError:
        return ""
    return ""
