"""Tests for line add, line set, and line drop.

Expected values come from the design of the CLI and its state file: section 1.2
for each record's fields, section 2.2 for the commands and the fields per kind,
and the plan's Amendment B (no units size question).
"""

import json
from pathlib import Path

from conftest import ran


def records(runbook: Path) -> dict[str, dict]:
    state = json.loads((runbook / "state.json").read_text())
    return {line["id"]: line for line in state["readiness"]}


def test_added_record_holds_its_kind_fields_and_shows_in_the_readiness_view(
    cli, runbook_dir
) -> None:
    rb = str(runbook_dir)
    added = ran(cli, "line", "add", "--runbook", rb, "--kind", "story", "--text", "a person sees x",
                "--done-when", "x shows")  # fmt: skip
    unit = ran(cli, "line", "add", "--runbook", rb, "--kind", "unit", "--name", "core",
               "--changes", "the core", "--owns", "a.py", "b.py#f", "--waits", "base: the types")  # fmt: skip

    assert records(runbook_dir)[added["id"]]["done_when"] == "x shows"
    assert records(runbook_dir)["core"] == {
        "kind": "unit", "id": "core", "changes": "the core", "owns": ["a.py", "b.py#f"],
        "provides": [], "consumes": [], "waits": [{"unit": "base", "needs": "the types"}],
    }  # fmt: skip
    assert unit["id"] == "core"
    view = (runbook_dir / "artifacts/readiness.md").read_text()
    assert f"- story {added['id']}:" in view
    assert "- unit core:" in view


def test_add_refuses_a_missing_field_a_foreign_field_a_duplicate_name_and_a_units_size(
    cli, runbook_dir
) -> None:
    rb = str(runbook_dir)
    ran(cli, "line", "add", "--runbook", rb, "--kind", "story", "--text", "t", code=2)
    ran(cli, "line", "add", "--runbook", rb, "--kind", "intent", "--text", "t", "--evidence", "e",
        code=2)  # fmt: skip
    contract = ("line", "add", "--runbook", rb, "--kind", "contract", "--name", "api",
                "--status", "open", "--boundary", "a to b")  # fmt: skip
    ran(cli, *contract)
    ran(cli, *contract, code=2)
    ran(cli, "line", "add", "--runbook", rb, "--kind", "size", "--question", "units",
        "--answer", "one", "--fact", "f", code=2)  # fmt: skip
    assert list(records(runbook_dir)) == ["api"]


def test_confirming_an_intent_needs_the_confirming_words(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    intent = ran(cli, "line", "add", "--runbook", rb, "--kind", "intent", "--text", "do x")["id"]
    ran(cli, "line", "set", "--runbook", rb, intent, "--status", "confirmed", code=2)
    ran(cli, "line", "set", "--runbook", rb, intent, "--status", "confirmed", "--by", "user: yes")
    assert records(runbook_dir)[intent] == {
        "kind": "intent", "id": intent, "text": "do x", "status": "confirmed", "by": "user: yes",
    }  # fmt: skip


def test_a_confirmed_intent_reopens_with_its_changed_text(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    intent = ran(cli, "line", "add", "--runbook", rb, "--kind", "intent", "--text", "do x")["id"]
    ran(cli, "line", "set", "--runbook", rb, intent, "--status", "confirmed", "--by", "user: yes")
    ran(cli, "line", "set", "--runbook", rb, intent, "--status", "open", "--text", "do y")
    assert records(runbook_dir)[intent] == {
        "kind": "intent", "id": intent, "text": "do y", "status": "open",
    }  # fmt: skip


def test_set_refuses_a_flag_the_change_would_drop(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    side = ran(cli, "line", "add", "--runbook", rb, "--kind", "side", "--text", "fix z")["id"]
    ran(cli, "line", "set", "--runbook", rb, side, "--sha", "abc1234", code=2)
    landing = ("--status", "landed", "--sha", "abc1234", "--subject", "fix: z")
    ran(cli, "line", "set", "--runbook", rb, side, *landing, "--by", "user", code=2)
    assert records(runbook_dir)[side]["status"] == "running"
    ran(cli, "line", "set", "--runbook", rb, side, *landing)
    held = records(runbook_dir)[side]
    assert (held["status"], held["sha"], held["subject"]) == ("landed", "abc1234", "fix: z")


def test_a_units_waits_are_cleared_by_the_flag_with_no_value(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    ran(cli, "line", "add", "--runbook", rb, "--kind", "unit", "--name", "a", "--changes", "c",
        "--owns", "a.py", "--waits", "b: code")  # fmt: skip
    ran(cli, "line", "set", "--runbook", rb, "a", "--waits")
    assert records(runbook_dir)["a"]["waits"] == []


def test_checking_a_must_verify_creates_the_known_record_it_became(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    verify = ran(cli, "line", "add", "--runbook", rb, "--kind", "must-verify", "--text", "x holds",
                 "--check", "run y")["id"]  # fmt: skip
    out = ran(cli, "line", "set", "--runbook", rb, verify, "--status", "checked",
              "--known-text", "x holds", "--source", "a.py:3")  # fmt: skip
    (known,) = out["created"]
    held = records(runbook_dir)
    assert held[verify]["result"] == known
    assert held[known]["kind"] == "known"
    assert held[known]["source"] == "a.py:3"


def test_answering_a_must_determine_creates_its_decision(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    ask = ran(cli, "line", "add", "--runbook", rb, "--kind", "must-determine", "--text", "a or b?")
    out = ran(cli, "line", "set", "--runbook", rb, ask["id"], "--status", "answered",
              "--text", "a")  # fmt: skip
    (decision,) = out["created"]
    held = records(runbook_dir)
    assert held[ask["id"]]["decision"] == decision
    assert held[decision]["kind"] == "decision"
    assert held[decision]["text"] == "a"


def test_set_refuses_a_status_the_kind_lacks(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    story = ran(cli, "line", "add", "--runbook", rb, "--kind", "story", "--text", "t",
                "--done-when", "d")["id"]  # fmt: skip
    ran(cli, "line", "set", "--runbook", rb, story, "--status", "confirmed", code=2)
    ran(cli, "line", "set", "--runbook", rb, story, "--done-when", "e")
    assert records(runbook_dir)[story]["done_when"] == "e"


def test_setting_a_check_on_an_assumed_record_turns_it_into_a_must_verify(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    assumed = ran(cli, "line", "add", "--runbook", rb, "--kind", "assumed", "--text", "x",
                  "--evidence", "e")["id"]  # fmt: skip
    out = ran(cli, "line", "set", "--runbook", rb, assumed, "--check", "run y")
    held = records(runbook_dir)
    assert assumed not in held
    assert held[out["id"]] == {
        "kind": "must-verify", "id": out["id"], "text": "x", "check": "run y", "status": "open",
    }  # fmt: skip


def test_drop_removes_the_record_and_logs_a_note(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    known = ran(cli, "line", "add", "--runbook", rb, "--kind", "known", "--text", "k",
                "--source", "s", "--read-on", "2026-12-18")["id"]  # fmt: skip
    assert ran(cli, "line", "drop", "--runbook", rb, known) == {"dropped": known}
    state = json.loads((runbook_dir / "state.json").read_text())
    assert state["readiness"] == []
    assert state["events"][-1]["kind"] == "note"
    ran(cli, "line", "drop", "--runbook", rb, known, code=2)
