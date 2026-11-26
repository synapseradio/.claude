"""The messages the hooks hand back when they find a mark.

The rule owns what a mark means; these builders own what to do about one. A
sentence stating a mark's meaning here would be the rule restated, so the
glosses live in the rule text alone and each mark carries its own act.

Every string here is read by an agent on a machine whose toolset this plugin
cannot know, so no generated line names a tool. Each line phrases the act to
perform rather than the call to make.
"""

from enum import StrEnum

from .marks import MARK_CARRY, MARK_RESOLVE

# A group heading the marks cannot carry, since only the hook knows this pass
# is a delegate's and that these lines reach no further from here.
RELAY_HEADING = "Someone above you settles these. Carry each one up in your report:"

# The notice's two headings. Each group states what it found, then what to do
# about it, since the agent reading it is still able to act.
SURVIVING_HEADING = "Still marked after the verification pass:"

# The heading a later pass blocks under when a line already sent back once
# still stands and the reply does not open on it. It states the check the
# hook runs, so the reader knows what passes it: verify-marks.py reads the
# reply's leading lines, skipping headings and labels ending in a colon.
STANDING_HEADING = (
    "Still marked after the verification pass. Open your {verb} on these lines: "
    "put each one ahead of every line that carries no mark, with at most a "
    "heading or a label ending in a colon above them. Copy each line without "
    'the leading "- " this notice adds to list it.'
)

# The heading a pass carries its findings under once the turn's blocks are
# spent. The pass can no longer block, so it states that the findings stand
# and where the next reply starts.
CAPPED_HEADING = (
    "This turn's block limit is reached, so this notice does not block. The "
    "findings below still stand. Open your next reply on them."
)

# The lead of a block: a finding followed by its act.
BLOCK_LEAD = (
    "Your {verb} carries unchecked claims. Act on each group below, then "
    "re-emit the whole {verb}.\n\n"
)

MENTION_HEADING = "Naming a mark in code rather than claiming under it, so left unchecked:"

# The heading and act for a fetch a permission check denied, where a mark
# followed with no other route tried. The denial closes one route; the act
# sends the writer down the others before a mark may stand.
DENIED_ROUTE_HEADING = (
    "A fetch for a source was denied, and a mark followed with no other route tried:"
)
DENIED_ROUTE_ACT = (
    "A denial closes the route below, not the source. Reach the same source now "
    "by another route in reach, such as another fetch tool or another command "
    "form, and put that source in place of the mark. A local or bundled copy is "
    "a different source, never a stand-in for this one. Where every route in "
    "reach fails, keep the mark and name beside it each route you tried and how "
    "it failed."
)

# The act for a mention, which no mark record can carry: a mention is exempt
# by its form, and only the writer knows whether the line also claims.
MENTION_ACT = (
    "Check each line below now. Where it states a claim of its own, resolve "
    "that claim. Where it only names the mark, say in the same sentence what "
    "became of the mark."
)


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


def _resolving(lines_by_mark) -> list[str]:
    """The groups a pass asks to settle now."""
    return [_sections(lines_by_mark, MARK_RESOLVE)] if lines_by_mark else []


def _mention_part(mentions) -> str:
    """The mention group: its heading, its act, then its lines."""
    return f"{MENTION_HEADING}\n{MENTION_ACT}\n\n" + _listing(mentions)


def _denied_route_part(routes) -> str:
    """The denied-route group: its heading, its act, then the denied fetches."""
    return f"{DENIED_ROUTE_HEADING}\n{DENIED_ROUTE_ACT}\n" + "\n".join(
        f"- {route}" for route in routes
    )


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
) -> str:
    """The message a Stop pass returns for what it found.

    `mode` picks the lead and the act each group is read under. A block
    asks the writer to resolve each group and re-emit; the capped mode
    carries that same block message under CAPPED_HEADING, since the pass can
    no longer block; a notice reports a surviving mark or a mention with
    the carry act, since the pass that could resolve it already ran. The
    model reads a notice as additionalContext and can still write each item
    into its reply or report, and the user sees the same text. A mention
    costs nothing to write and exempts the line it sits on, so it reaches
    the reader here rather than passing in silence.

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
    over waits on that route.
    """
    verb = "report" if delegate else "reply"
    if mode is Mode.NOTICE:
        parts = []
        if lines_by_mark:
            parts.append(f"{SURVIVING_HEADING}\n\n" + _sections(lines_by_mark, MARK_CARRY))
    else:
        parts = _resolving(lines_by_mark)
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
        Mode.NOTICE: "",
    }[mode].format(verb=verb)
    return lead + "\n\n".join(parts)


def build_context(lines_by_mark) -> str:
    """The additionalContext the batch pass hands back mid-turn.

    Stated as a finding followed by its act, since additionalContext framed as
    an out-of-band command can read as an injection, per
    https://code.claude.com/docs/en/hooks
    """
    return (
        "Text written earlier in this turn carries unchecked claims. Act on each "
        "group below before your next step, and build nothing on them until then.\n\n"
        + "\n\n".join(_resolving(lines_by_mark))
    )
