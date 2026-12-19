"""`pass move`: `command-line.md` section 3.5, one test per row of the move table.

A test that starts at a pass other than align puts the run book there by
editing its stored stage, since reaching each pass through the commands would
repeat the gates under test.
"""

from pathlib import Path

import pytest

PASSES = ("align", "size", "gather", "settle", "ask", "write", "verify", "exit")


def move(cli, runbook: Path, to: str) -> tuple[int, dict]:
    result = cli("pass move", {"to": to}, runbook=runbook)
    return result.code, result.response


def moved(cli, runbook: Path, to: str) -> dict:
    response = cli.ok("pass move", {"to": to}, runbook=runbook)
    assert cli.ok("status", runbook=runbook)["pass"] == to
    return response


def unmet(cli, runbook: Path, to: str) -> dict:
    """The `gate_unmet` refusal of a move, after checking the pass did not change."""
    before = cli.state(runbook)["planning"]
    code, response = move(cli, runbook, to)
    assert (code, response["reason"]) == (1, "gate_unmet"), response
    assert cli.state(runbook)["planning"] == before
    return response


@pytest.mark.parametrize("start", [p for p in PASSES if p != "align"])
def test_any_pass_moves_to_align(cli, runbook: Path, start: str) -> None:
    cli.set_stage(runbook, "planning", **{"pass": start})
    assert moved(cli, runbook, "align") == {"ok": True, "from": start, "to": "align"}


@pytest.mark.parametrize(
    ("start", "to"),
    [
        ("gather", "size"),
        ("ask", "settle"),
        ("write", "settle"),
        ("verify", "gather"),
        ("verify", "write"),
        ("exit", "settle"),
    ],
)
def test_an_ungated_move_is_made(cli, runbook: Path, start: str, to: str) -> None:
    cli.set_stage(runbook, "planning", **{"pass": start})
    assert moved(cli, runbook, to) == {"ok": True, "from": start, "to": to}


@pytest.mark.parametrize(
    ("start", "to"),
    [("align", "align"), ("align", "gather"), ("size", "write"), ("exit", "verify")],
)
def test_a_move_outside_the_table_is_refused(cli, runbook: Path, start: str, to: str) -> None:
    cli.set_stage(runbook, "planning", **{"pass": start})
    assert move(cli, runbook, to) == (
        1,
        {"ok": False, "reason": "move_not_legal", "from": start, "to": to},
    )


def test_align_to_size_needs_a_confirmed_intent_and_a_story(cli, plans, runbook: Path) -> None:
    cli.ok(
        "record add", {"kind": "intent", "text": "Colours follow the terminal."}, runbook=runbook
    )
    assert unmet(cli, runbook, "size") == {
        "ok": False,
        "reason": "gate_unmet",
        "unmet": ["no_confirmed_intent", "no_story"],
        "records": [],
        "problems": [],
    }
    cli.ok(
        "record set",
        {"id": "intent-1", "status": "confirmed", "confirmed_by": {"who": "u", "words": "yes"}},
        runbook=runbook,
    )
    plans.story(runbook)
    assert moved(cli, runbook, "size") == {"ok": True, "from": "align", "to": "size"}


def test_size_to_gather_needs_the_repos_and_sessions_answers(cli, plans, runbook: Path) -> None:
    cli.set_stage(runbook, "planning", **{"pass": "size"})
    response = unmet(cli, runbook, "gather")
    assert (response["unmet"], response["records"]) == (["size_unanswered"], ["repos", "sessions"])
    cli.ok(
        "record add",
        {"kind": "size", "question": "repos", "answer": "one", "fact": "one"},
        runbook=runbook,
    )
    assert unmet(cli, runbook, "gather")["records"] == ["sessions"]
    cli.ok(
        "record add",
        {"kind": "size", "question": "sessions", "answer": "one", "fact": "one"},
        runbook=runbook,
    )
    assert moved(cli, runbook, "gather")["to"] == "gather"


def test_gather_to_settle_needs_no_assumption_no_open_check_and_a_unit(
    cli, plans, runbook: Path
) -> None:
    cli.set_stage(runbook, "planning", **{"pass": "gather"})
    cli.ok("record add", {"kind": "assumed", "text": "a", "evidence": "e"}, runbook=runbook)
    cli.ok("record add", {"kind": "must-verify", "text": "v", "check": "c"}, runbook=runbook)
    response = unmet(cli, runbook, "settle")
    assert (response["unmet"], response["records"]) == (
        ["assumed_remains", "must_verify_open", "no_unit"],
        ["assumed-1", "must-verify-1"],
    )
    cli.ok("record drop", {"id": "assumed-1"}, runbook=runbook)
    cli.ok(
        "record set",
        {"id": "must-verify-1", "status": "checked", "known": {"text": "k", "source": "s"}},
        runbook=runbook,
    )
    plans.unit(runbook, "palette", ["src/meter/palette.ts"])
    assert moved(cli, runbook, "settle")["from"] == "gather"


def test_gather_to_settle_for_a_coordinator_needs_waves_that_hold(
    cli, plans, runbook: Path
) -> None:
    cli.set_stage(runbook, "planning", **{"pass": "gather"})
    plans.unit(runbook, "palette", ["src/meter/palette.ts"])
    plans.unit(runbook, "legend", ["src/meter/palette.ts"])
    response = unmet(cli, runbook, "settle")
    assert response["unmet"] == ["waves_problems"]
    assert response["problems"] == [
        {"code": "path_owned_twice", "units": ["legend", "palette"], "path": "src/meter/palette.ts"}
    ]
    cli.ok("record set", {"id": "legend", "owns": ["src/meter/legend.ts"]}, runbook=runbook)
    assert moved(cli, runbook, "settle")["to"] == "settle"


def test_settle_to_gather_needs_an_open_must_verify(cli, runbook: Path) -> None:
    cli.set_stage(runbook, "planning", **{"pass": "settle"})
    assert unmet(cli, runbook, "gather")["unmet"] == ["no_open_must_verify"]
    cli.ok("record add", {"kind": "must-verify", "text": "v", "check": "c"}, runbook=runbook)
    assert moved(cli, runbook, "gather")["to"] == "gather"


def test_settle_to_ask_needs_an_open_must_determine(cli, runbook: Path) -> None:
    cli.set_stage(runbook, "planning", **{"pass": "settle"})
    assert unmet(cli, runbook, "ask")["unmet"] == ["no_open_must_determine"]
    cli.ok("record add", {"kind": "must-determine", "text": "d"}, runbook=runbook)
    assert moved(cli, runbook, "ask")["to"] == "ask"


@pytest.mark.parametrize("start", ["settle", "ask"])
def test_a_move_to_write_needs_nothing_open(cli, runbook: Path, start: str) -> None:
    cli.set_stage(runbook, "planning", **{"pass": start})
    cli.ok("record add", {"kind": "must-verify", "text": "v", "check": "c"}, runbook=runbook)
    cli.ok("record add", {"kind": "must-determine", "text": "d"}, runbook=runbook)
    response = unmet(cli, runbook, "write")
    assert (response["unmet"], response["records"]) == (
        ["must_verify_open", "must_determine_open"],
        ["must-verify-1", "must-determine-1"],
    )
    cli.ok(
        "record set",
        {"id": "must-verify-1", "status": "checked", "known": {"text": "k", "source": "s"}},
        runbook=runbook,
    )
    cli.ok(
        "record set",
        {"id": "must-determine-1", "status": "answered", "decision": {"text": "t"}},
        runbook=runbook,
    )
    assert moved(cli, runbook, "write") == {"ok": True, "from": start, "to": "write"}


@pytest.mark.parametrize(("start", "to"), [("write", "verify"), ("verify", "exit")])
def test_a_move_toward_exit_needs_a_plan_that_validates(
    cli, brief: Path, start: str, to: str
) -> None:
    cli.set_stage(brief, "planning", **{"pass": start})
    cli.ok("record add", {"kind": "story", "text": "x", "done_when": "y"}, runbook=brief)
    response = unmet(cli, brief, to)
    assert response["unmet"] == ["validation_problems"]
    assert response["problems"] == [
        {"code": "record_field_missing", "id": "story-2", "field": "check"}
    ]
    cli.ok("record drop", {"id": "story-2"}, runbook=brief)
    assert moved(cli, brief, to) == {"ok": True, "from": start, "to": to}


@pytest.mark.parametrize("to", ["align", "settle"])
def test_a_published_plan_moves_back_to_planning(cli, runbook: Path, to: str) -> None:
    cli.set_stage(runbook, "published", **{"pass": "exit"})
    assert moved(cli, runbook, to) == {"ok": True, "from": "published", "to": to}
    assert cli.ok("status", runbook=runbook)["stage"] == "planning"


def test_a_published_plan_moves_nowhere_else(cli, runbook: Path) -> None:
    cli.set_stage(runbook, "published", **{"pass": "exit"})
    assert move(cli, runbook, "write")[1] == {
        "ok": False,
        "reason": "move_not_legal",
        "from": "published",
        "to": "write",
    }


def test_an_approved_plan_moves_nowhere(cli, runbook: Path) -> None:
    cli.set_stage(runbook, "approved")
    assert move(cli, runbook, "align") == (
        1,
        {"ok": False, "reason": "stage_closed", "stage": "approved"},
    )


def test_a_move_leaves_the_wait_standing(cli, runbook: Path) -> None:
    cli.set_stage(runbook, "planning", **{"pass": "gather"})
    cli.ok("wait set", {"on": "delegate", "note": "cuts meter-colours into units"}, runbook=runbook)
    moved(cli, runbook, "size")
    assert cli.ok("status", runbook=runbook)["wait"] == {
        "on": "delegate",
        "note": "cuts meter-colours into units",
    }


def test_a_move_to_no_pass_is_malformed(cli, runbook: Path) -> None:
    assert move(cli, runbook, "review") == (
        2,
        {"ok": False, "reason": "field_invalid", "field": "to"},
    )
