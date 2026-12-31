#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
"""PostToolUse hook: retain each online research call into research::<repo>.

Covers WebFetch, WebSearch, the parallel, linkup and tavily MCP tools, and Bash
calls running the tvly CLI or fetching over http with curl. Outside a git
repository the bank is research::general. The hook never blocks the session: any
failure reaching the server exits 0 without output.
"""

import contextlib
import json
import re
import sys
import tempfile
from pathlib import Path

from hindsight_retain import repo_name, retain

TURN_MARKERS = Path(tempfile.gettempdir()) / "hindsight-research-turn"

MAX_CHARS = 40_000
RESEARCH_TOOL = re.compile(
    r"^(WebFetch|WebSearch|mcp__linkup__.*|mcp__plugin_parallel_parallel-search__.*|mcp__.*tavily.*)$"
)
RESEARCH_COMMAND = re.compile(
    r"(^|[\s;&|(])(tvly\s|curl\s[^|;&]*https?://(?!localhost[:/]|127\.|\[::1\]))"
)


def is_research(tool, tool_input) -> bool:
    if RESEARCH_TOOL.match(tool):
        return True
    return tool == "Bash" and bool(RESEARCH_COMMAND.search(tool_input.get("command", "")))


def mark_turn(payload) -> None:
    """Flag the main session's turn as research, for the Stop hook that retains its report.

    A call inside a delegate carries agent_id; the delegate's own stop hook covers it.
    """
    session = payload.get("session_id")
    if not session or payload.get("agent_id"):
        return
    TURN_MARKERS.mkdir(parents=True, exist_ok=True)
    (TURN_MARKERS / session).touch()


def response_text(response) -> str:
    if isinstance(response, str):
        return response
    return json.dumps(response, ensure_ascii=False)


def main() -> None:
    payload = json.load(sys.stdin)
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}
    if not is_research(tool, tool_input):
        return
    mark_turn(payload)
    repo = repo_name(payload.get("cwd") or ".")
    bank = f"research::{repo}" if repo else "research::general"
    content = (
        f"Online research through {tool}.\n"
        f"Request: {json.dumps(tool_input, ensure_ascii=False)}\n\n"
        f"Result:\n{response_text(payload.get('tool_response'))[:MAX_CHARS]}"
    )
    retain(
        bank,
        content,
        document_id=f"research:{payload.get('session_id', 'session')}:{payload.get('tool_use_id', tool)}",
        tags=["source:research", f"tool:{tool}", f"repo:{repo or 'none'}"],
        context=f"online research via {tool}",
    )


if __name__ == "__main__":
    with contextlib.suppress(Exception):
        main()
