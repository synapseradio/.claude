"""The messages the hooks hand back when they find a mark.

Every string here is read by an agent on a machine whose toolset this plugin
cannot know, so no generated line names a tool. Each line phrases the act to
perform rather than the call to make.
"""

from dataclasses import dataclass
from enum import StrEnum

from .marks import MARK_CARRY, MARK_CITE, MARK_RESOLVE, RELAY_MARKS, UNSOURCED_MARK

# A group heading the marks cannot carry, since only the hook knows this pass
# is a delegate's and that these lines reach no further from here.
RELAY_HEADING = "Carry each one up in your report:"

# The heading a later pass blocks under when a line already sent back once
# still stands and the reply does not open on it.
STANDING_HEADING = (
    "Still marked after the verification pass. Resolve each line below where "
    "a route to its check remains. Open your {verb} on each line whose every "
    "route has failed: put each one ahead of every line that carries no mark, "
    "with at most a heading or a label ending in a colon above them. Copy each "
    'line without the leading "- " this notice adds to list it.'
)

# The heading a pass carries its findings under once the turn's blocks are
# spent. The pass cannot block, so it states that the findings stand and
# where the next reply starts.
CAPPED_HEADING = (
    "This turn's block limit is reached, so this notice does not block. The "
    "findings below still stand. Open your next reply on them."
)

BLOCK_LEAD = (
    "Your {verb} carries unchecked claims. Act on each group below, then "
    "re-emit the whole {verb}, leaving every other sentence as it was.\n\n"
)

# A notice continues a delegate, and the delegate's last message is the only
# report its caller receives, so the notice asks for the whole report again.
DELEGATE_NOTICE_LEAD = (
    "Act on each group below, then re-emit your whole report, leaving every "
    "other sentence as it was.\n\n"
)

MENTION_HEADING = (
    "Naming a mark in code or beside its name rather than claiming under it, so left unchecked:"
)

DENIED_ROUTE_HEADING = (
    "A fetch for a source was denied, and a mark followed with no other route tried:"
)
DENIED_ROUTE_ACT = (
    "Reach the source behind the fetch below by every other route in reach "
    "now, and put that source in place of the mark."
)

UNMARKED_HEADING = "Each line below lost its mark with no source put in its place."

DEAD_HEADING = "These citations point at no source."
DEAD_ACT = (
    "Open the source each claim rests on and correct its citation to the path "
    "and line, or the URL, that holds it. Write a path a reader can open: from "
    "the repository root or in full. Where the token names no source, such as "
    "an example or a host and port, move it into a fenced code block. Where no "
    "source backs the claim, end its clause with the mark for an unsourced "
    "claim, " + UNSOURCED_MARK + "."
)

# The head of a handback report let through with citations still dead, which
# the report's reader sees in place of the finding the writer could not clear.
REPORT_FLAG_HEADING = "This report left citations that point at no source:"

# The act for a mention, which no mark record can carry: a mention is exempt
# by its form, and only the writer knows whether the line also claims.
MENTION_ACT = "Check each line below now. Where it states a claim of its own, resolve that claim."


def _listing(lines_by_mark) -> str:
    """The found lines, grouped under the glyph each one carries."""
    return "\n\n".join(
        f"{mark}\n" + "\n".join(f"- {line}" for line in lines)
        for mark, lines in lines_by_mark.items()
    )


def _sections(lines_by_mark, instruction) -> str:
    """One subsection per detected mark: the glyph, its act, then its lines.

    Iterating the marks found rather than the vocabulary is what keeps a
    reply carrying one mark from reading an instruction about another.
    """
    return "\n\n".join(
        f"{mark}\n{instruction[mark]}\n" + "\n".join(f"- {line}" for line in lines)
        for mark, lines in lines_by_mark.items()
    )


def _mention_part(mentions) -> str:
    return f"{MENTION_HEADING}\n{MENTION_ACT}\n\n" + _listing(mentions)


def _denied_route_part(routes) -> str:
    return f"{DENIED_ROUTE_HEADING}\n{DENIED_ROUTE_ACT}\n" + "\n".join(
        f"- {route}" for route in routes
    )


class DeadReason(StrEnum):
    NO_FILE = "no file at that path"
    NOT_A_FILE = "that path is not a file"
    SHORT = "the file"
    BAD_RANGE = "the line range is not valid"
    PAGE_MISSING = "the page"
    UNREACHABLE = "the page cannot be reached"


@dataclass(frozen=True)
class DeadCitation:
    """A citation that names no source, and what the check found."""

    token: str
    reason: DeadReason
    detail: str  # a phrase that follows the reason, such as "holds 120 lines" or "answers 404"


def _dead_item(dead) -> str:
    found = f"{dead.reason.value} {dead.detail}".rstrip()
    return f"- `{dead.token}`: {found}"


def _unmarked_part(unmarked, verb) -> str:
    return f"{UNMARKED_HEADING}\n\n" + "\n\n".join(
        f"{mark}\n{MARK_CITE[mark].format(verb=verb)}\n" + "\n".join(f"- {line}" for line in lines)
        for mark, lines in unmarked.items()
    )


def _dead_part(dead) -> str:
    return f"{DEAD_HEADING}\n{DEAD_ACT}\n" + "\n".join(_dead_item(item) for item in dead)


def build_report_flag(dead, unmarked) -> str:
    """The lines that lead a handback report let through with citation findings standing.

    The reader of the report never saw the block messages, so this lists the
    findings alone, without an act for the writer.
    """
    items = [_dead_item(item) for item in dead]
    items += [f"- {line}" for lines in unmarked.values() for line in lines]
    return f"{REPORT_FLAG_HEADING}\n" + "\n".join(items)


class Mode(StrEnum):
    """What a pass does with its findings: block on them, carry them past the cap, or report them."""

    BLOCK = "block"
    CAPPED = "capped"
    NOTICE = "notice"


def build_findings(
    mode,
    lines_by_mark,
    carried=None,
    delegate=False,
    standing=None,
    mentions=None,
    routes=None,
    unmarked=None,
    dead=None,
) -> str:
    """The message a Stop pass returns for what it found.

    `mode` picks the lead and the act each group is read under. A block
    asks the writer to resolve each group and re-emit; the capped mode
    carries that same block message under CAPPED_HEADING; a notice reports
    relayed lines and mentions with the carry act, since the pass that could
    resolve them already ran. A mention costs nothing to write and exempts
    the line it sits on, so it reaches the reader here rather than passing
    in silence.

    `lines_by_mark` holds the found lines keyed by mark. `carried` holds the
    lines a delegate hands upward, keyed by mark, and is empty at top level,
    where the caller is the user and every mark resolves here. Without it a
    delegate's report whose only mark rides up produces no output at all, and
    the question dies where it was written. `delegate` picks the noun for
    what gets re-emitted. `standing` holds the lines a block already sent back once,
    which a later pass found still marked and not yet opened on, keyed by
    mark. `mentions` holds the lines naming a mark rather than claiming
    under it, which ride in the message so the model reads them with it.
    `routes` holds each fetch a permission check denied where a mark followed
    with no other route tried, and leads the message, since the mark it sits
    over waits on that route. `unmarked` holds the reply lines that answer a
    line a block sent back for its source mark and carry neither that mark
    nor a source, keyed by the mark the sent line carried. `dead` holds each
    citation that points at no source. Both sit beside the marks they concern
    and ride only in a block or a capped notice.
    """
    verb = "report" if delegate else "reply"
    resolving = lines_by_mark and mode is not Mode.NOTICE
    parts = [_sections(lines_by_mark, MARK_RESOLVE)] if resolving else []
    if unmarked and mode is not Mode.NOTICE:
        parts.append(_unmarked_part(unmarked, verb))
    if dead and mode is not Mode.NOTICE:
        parts.append(_dead_part(dead))
    if routes:
        parts.insert(0, _denied_route_part(routes))
    if standing:
        parts.append(STANDING_HEADING.format(verb=verb) + "\n\n" + _sections(standing, MARK_CARRY))
    if carried:
        parts.append(f"{RELAY_HEADING}\n\n" + _sections(carried, MARK_CARRY))
    if mentions:
        parts.append(_mention_part(mentions))
    lead = {
        Mode.BLOCK: BLOCK_LEAD,
        Mode.CAPPED: f"{CAPPED_HEADING}\n\n{BLOCK_LEAD}",
        Mode.NOTICE: DELEGATE_NOTICE_LEAD if delegate else "",
    }[mode].format(verb=verb)
    return lead + "\n\n".join(parts)


def build_context(lines_by_mark, delegate=False) -> str:
    """The additionalContext the batch pass hands back mid-turn.

    A delegate reaches its caller only through its report, so with `delegate`
    set each relaying mark rides up under RELAY_HEADING with its carry act, as
    at SubagentStop, and every other mark keeps its resolve act.

    Stated as a finding followed by its act, since additionalContext framed as
    an out-of-band command can read as an injection, per
    https://code.claude.com/docs/en/hooks
    """
    carried = {
        mark: lines for mark, lines in lines_by_mark.items() if delegate and mark in RELAY_MARKS
    }
    resolving = {mark: lines for mark, lines in lines_by_mark.items() if mark not in carried}
    parts = [_sections(resolving, MARK_RESOLVE)] if resolving else []
    if carried:
        parts.append(f"{RELAY_HEADING}\n\n" + _sections(carried, MARK_CARRY))
    return (
        "Text written earlier in this turn carries unchecked claims. Act on each "
        "group below before your next step.\n\n" + "\n\n".join(parts)
    )
