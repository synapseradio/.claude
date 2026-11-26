"""The epistemic-mark vocabulary these hooks enforce.

Every other module reads the vocabulary from here and writes no mark token as
a literal. tests/test_delivery.py compares it against the rule text that
teaches it.

A mark's meaning lives in that rule text and nowhere here. What lives here is
what to do about a mark, which is the plugin's half of the pair.
"""

from dataclasses import dataclass

# A label names what the mark asks for. It is the class: nothing groups the
# marks above this, since each one carries its own two acts.
NEEDS_CITATION = "needs_citation"
NEEDS_VERIFICATION = "needs_verification"
ESCALATE_DECISION = "escalate_decision"
ASK_USER = "ask_user"

# The labels whose answer sits outside the agent that wrote the mark, so a
# delegate's Stop and PostToolBatch passes leave them for the report rather
# than resolving them in place.
RELAYING = frozenset({ESCALATE_DECISION, ASK_USER})


@dataclass(frozen=True)
class Mark:
    """A mark, its label, and the two acts that close it.

    `resolve` is the act when the mark can be settled in this pass. `carry` is
    the act when it cannot and the mark travels in the report instead. Every
    mark has both, since an unsourced claim left unground rides up exactly as
    an escalation does. No instruction names a tool, because the agent reading
    it runs on a machine whose toolset this plugin cannot know.
    """

    token: str
    label: str
    name: str
    resolve: str
    carry: str
    # The act when a reply drops the mark and puts no source in its place.
    # Empty for a mark that takes no source. `{verb}` names what the writer
    # re-emits.
    cite: str = ""


VOCABULARY = (
    Mark(
        token="[?]",
        label=NEEDS_CITATION,
        name="the unsourced mark",
        resolve=(
            "Resolve each claim below now with the cheapest check that settles "
            "it: read the code it describes or fetch the page it rests on. "
            "Replace the mark in place with that source. Narrow a claim the "
            "evidence narrows. Remove a claim the evidence contradicts."
        ),
        carry=(
            "After the marked lines, state the evidence each claim waits on, and "
            "each route to it you tried and how it failed."
        ),
        cite=(
            "Put beside each claim below the source that backs it: a path with "
            "its line, a URL, or the command whose output shows it. Where no "
            "source backs it, put the mark back and open your {verb} on the "
            "line. Where the evidence contradicts it, remove the claim."
        ),
    ),
    Mark(
        token="[.?]",
        label=NEEDS_VERIFICATION,
        name="the secondhand mark",
        resolve=(
            "Check each claim below against its own source now, and put that "
            "source in place of the mark. Narrow or remove a claim the source "
            "does not back."
        ),
        carry=(
            "After the marked lines, say in the first person what you did about "
            "each claim and why, and name the source that would settle it."
        ),
        cite=(
            "Put beside each claim below the citation it arrived with, or the "
            "source you found: a path with its line, a URL, or the command "
            "whose output shows it. Where no source backs it, put the mark back "
            "and open your {verb} on the line. Where the source contradicts it, "
            "remove the claim."
        ),
    ),
    Mark(
        token="[^?]",
        label=ESCALATE_DECISION,
        name="the caller's mark",
        resolve=(
            "Put the question behind each line below to your caller now, with the "
            "options you would offer. Replace the mark with the answer."
        ),
        carry=(
            "Leave each line below exactly as it stands, copying it without the "
            'leading "- " this notice adds to list it. After the marked lines, '
            "give the options you would have offered for each."
        ),
    ),
    Mark(
        token="[!?]",
        label=ASK_USER,
        name="the standing question",
        resolve=(
            "Put the question behind each line below to a person now, with the "
            "options you would offer. Replace the mark with their answer, and "
            "never answer it yourself."
        ),
        carry=(
            "Leave each line below exactly as it stands, copying it without the "
            'leading "- " this notice adds to list it. After the marked lines, '
            "give the options you would have offered for each."
        ),
    ),
)

MARKS = tuple(mark.token for mark in VOCABULARY)

# The marks a claim takes in place of its source. A decision mark asks a
# question rather than standing in for a source, so it never counts here.
SOURCE_MARKS = tuple(
    mark.token for mark in VOCABULARY if mark.label in {NEEDS_CITATION, NEEDS_VERIFICATION}
)

# The mark a claim takes where no source backs it.
UNSOURCED_MARK = next(mark.token for mark in VOCABULARY if mark.label == NEEDS_CITATION)

MARK_CITE = {mark.token: mark.cite for mark in VOCABULARY if mark.cite}

MARK_NAMES = {mark.token: mark.name for mark in VOCABULARY}

MARK_RESOLVE = {mark.token: mark.resolve for mark in VOCABULARY}

MARK_CARRY = {mark.token: mark.carry for mark in VOCABULARY}

# Every token a delegate leaves for its report instead of resolving itself. A
# single token would drop the second one silently, which is what the split of
# the escalation mark into a caller's mark and a standing question introduced.
RELAY_MARKS = tuple(mark.token for mark in VOCABULARY if mark.label in RELAYING)
