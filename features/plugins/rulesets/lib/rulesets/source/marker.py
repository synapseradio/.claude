"""The rule marker comment: written before a rule's text in a render and in a delivery, and read from a line."""

from __future__ import annotations

import dataclasses
import re

_MARKER = re.compile(r"<!-- rule: (?P<rule>[^\s@]+)(?: variant: (?P<variant>\S+))? -->")


@dataclasses.dataclass(frozen=True)
class Marker:
    """What a marker line says it is: a rule's default form, or one of its variants."""

    rule: str
    variant: str | None


def marker(rule: str, variant: str | None) -> str:
    """The marker line for a rule's default form (`variant` None) or for one of its variants."""
    if variant is None:
        return f"<!-- rule: {rule} -->"
    return f"<!-- rule: {rule} variant: {variant} -->"


def read_marker(line: str) -> Marker | None:
    """The marker a line is, or None where it is any other line."""
    found = _MARKER.fullmatch(line.rstrip())
    if found is None:
        return None
    return Marker(rule=found["rule"], variant=found["variant"])


def under_marker(rule: str, text: str) -> str:
    """A rule's text under its marker and a blank line, whether or not the text names itself."""
    return f"{marker(rule, None)}\n\n{text}"


def _opens_with_own_heading(rule: str, text: str) -> bool:
    first_line = text.partition("\n")[0].removesuffix("\r")
    return re.fullmatch(rf"#{{1,6}} +{re.escape(rule)}", first_line) is not None


def delivered(rule: str, text: str) -> str:
    """A rule's text as delivery puts it into a context.

    A text that opens with its own heading goes as it is, since the heading names the rule. Any
    other text goes under the rule's marker. A line break ends the result so the next rule's
    opening starts on a line of its own.
    """
    sent = text if _opens_with_own_heading(rule, text) else under_marker(rule, text)
    return sent if sent.endswith("\n") else f"{sent}\n"
