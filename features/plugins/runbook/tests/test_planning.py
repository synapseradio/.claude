"""Planning, from opening a run book to the exit pass."""

from pathlib import Path

from conftest import Cli
from plans import SESSION

INTENT, CONFIRM_INTENT, STORY, REPOS, SESSIONS, PALETTE, PLAN_FIELDS = SESSION


def move(cli: Cli, runbook: Path, to: str) -> dict:
    return cli.ok("pass move", {"to": to}, runbook=runbook)


def records_by_id(cli: Cli, runbook: Path) -> dict[str, dict]:
    return {record["id"]: record for record in cli.ok("record list", runbook=runbook)["records"]}


def test_a_planner_that_lost_its_context_picks_the_plan_up_where_it_stopped(cli: Cli) -> None:
    opening = {
        "name": "usage-meter",
        "directory": str(cli.repo),
        "home_template": "~/plans/{project}/{plan}.runbook",
    }
    first = cli.ok("open", opening)
    runbook = cli.home / "plans/term-app/usage-meter.runbook"
    assert (first["runbook"], first["created"]) == (str(runbook), True)

    started = cli.ok("status", runbook=runbook)
    assert (started["stage"], started["pass"], started["wait"]) == (
        "planning",
        "align",
        {"on": "nothing"},
    )
    assert started["run"] == {"state": "not_approved"}

    for command, data in (INTENT, CONFIRM_INTENT, STORY):
        cli.ok(command, data, runbook=runbook)
    wait = {"on": "delegate", "note": "reads the meter module"}
    cli.ok("wait set", wait, runbook=runbook)
    move(cli, runbook, "size")
    stopped = cli.ok("status", runbook=runbook)
    records = cli.ok("record list", runbook=runbook)["records"]

    again = cli.ok("open", opening)
    assert (again["runbook"], again["created"]) == (str(runbook), False)
    assert cli.ok("status", runbook=runbook) == stopped
    assert (stopped["pass"], stopped["wait"]) == ("size", wait)
    assert cli.ok("record list", runbook=runbook)["records"] == records
    assert [record["kind"] for record in records] == ["intent", "story"]


def test_a_planner_stores_what_it_learns_and_closes_each_unknown_with_what_closed_it(
    cli: Cli,
) -> None:
    runbook = cli.open()
    cli.ok(
        "record add",
        {
            "kind": "known",
            "text": "The legend reads its colours from a table in legend.ts.",
            "source": "src/meter/legend.ts",
        },
        runbook=runbook,
    )
    cli.ok(
        "record add",
        {
            "kind": "must-verify",
            "text": "Bright black stays at index 8 on a sixteen-colour terminal.",
            "check": "read src/meter/palette.ts",
        },
        runbook=runbook,
    )
    cli.ok(
        "record add",
        {"kind": "must-determine", "text": "Whether the meter keeps a truecolor path."},
        runbook=runbook,
    )
    assert cli.ok("status", runbook=runbook)["open"] == {
        "must_verify": ["must-verify-1"],
        "must_determine": ["must-determine-1"],
    }

    checked = cli.ok(
        "record set",
        {
            "id": "must-verify-1",
            "status": "checked",
            "known": {
                "text": "The table keeps bright black at index 8.",
                "source": "palette.ts:12",
            },
        },
        runbook=runbook,
    )
    answered = cli.ok(
        "record set",
        {
            "id": "must-determine-1",
            "status": "answered",
            "decision": {"text": "Keep the sixteen-colour fallback.", "source": "said"},
        },
        runbook=runbook,
    )
    assert (checked["status"], checked["created"]) == ("checked", ["known-2"])
    assert (answered["status"], answered["created"]) == ("answered", ["decision-1"])

    records = records_by_id(cli, runbook)
    assert records["known-1"]["text"] == "The legend reads its colours from a table in legend.ts."
    assert records["must-verify-1"]["status"] == "checked"
    assert records["known-2"]["text"] == "The table keeps bright black at index 8."
    assert records["known-2"]["source"] == "palette.ts:12"
    assert records["must-determine-1"]["status"] == "answered"
    assert records["decision-1"]["text"] == "Keep the sixteen-colour fallback."
    assert records["decision-1"]["status"] == "confirmed"
    assert cli.ok("status", runbook=runbook)["open"] == {"must_verify": [], "must_determine": []}


def test_a_planner_walks_the_passes_from_align_to_exit_held_at_each_gate_until_it_is_met(
    cli: Cli,
) -> None:
    runbook = cli.open()
    cli.ok(*INTENT, runbook=runbook)
    cli.ok(*STORY, runbook=runbook)

    code, held = cli.refused("pass move", {"to": "size"}, runbook=runbook)
    assert (code, held["reason"], held["unmet"]) == (1, "gate_unmet", ["no_confirmed_intent"])
    cli.ok(*CONFIRM_INTENT, runbook=runbook)
    assert move(cli, runbook, "size") == {"ok": True, "from": "align", "to": "size"}

    cli.ok(*REPOS, runbook=runbook)
    cli.ok(*SESSIONS, runbook=runbook)
    assert move(cli, runbook, "gather")["to"] == "gather"

    cli.ok(
        "record add",
        {"kind": "must-verify", "text": "The fallback table exists.", "check": "read palette.ts"},
        runbook=runbook,
    )
    code, held = cli.refused("pass move", {"to": "settle"}, runbook=runbook)
    assert (code, held["reason"], sorted(held["unmet"])) == (
        1,
        "gate_unmet",
        ["must_verify_open", "no_unit"],
    )
    assert held["records"] == ["must-verify-1"]
    cli.ok(*PALETTE, runbook=runbook)
    known = {"text": "The fallback table exists.", "source": "palette.ts:12"}
    cli.ok(
        "record set", {"id": "must-verify-1", "status": "checked", "known": known}, runbook=runbook
    )
    assert move(cli, runbook, "settle")["to"] == "settle"

    cli.ok(
        "record add",
        {"kind": "must-determine", "text": "Whether truecolor stays."},
        runbook=runbook,
    )
    assert move(cli, runbook, "ask")["to"] == "ask"
    code, held = cli.refused("pass move", {"to": "write"}, runbook=runbook)
    assert (code, held["reason"], held["unmet"], held["records"]) == (
        1,
        "gate_unmet",
        ["must_determine_open"],
        ["must-determine-1"],
    )
    decision = {"text": "Keep the fallback.", "source": "said"}
    cli.ok(
        "record set",
        {"id": "must-determine-1", "status": "answered", "decision": decision},
        runbook=runbook,
    )
    assert move(cli, runbook, "write")["to"] == "write"

    code, held = cli.refused("pass move", {"to": "verify"}, runbook=runbook)
    assert (code, held["reason"], held["unmet"]) == (1, "gate_unmet", ["validation_problems"])
    assert held["problems"], "the refusal says what validation found"
    cli.ok(*PLAN_FIELDS, runbook=runbook)
    assert move(cli, runbook, "verify")["to"] == "verify"
    assert move(cli, runbook, "exit") == {"ok": True, "from": "verify", "to": "exit"}
    assert cli.ok("status", runbook=runbook)["pass"] == "exit"


def test_a_planner_sees_what_planning_waits_on_until_the_wait_is_cleared(cli: Cli) -> None:
    runbook = cli.open()
    cli.ok(
        "record add",
        {"kind": "must-determine", "text": "Whether truecolor stays."},
        runbook=runbook,
    )

    delegate = {"on": "delegate", "note": "cuts meter-colours into units"}
    assert cli.ok("wait set", delegate, runbook=runbook)["wait"] == delegate
    assert cli.ok("status", runbook=runbook)["wait"] == delegate

    answer = {"on": "answer", "from": "user"}
    cli.ok("wait set", answer, runbook=runbook)
    assert cli.ok("status", runbook=runbook)["wait"] == {**answer, "records": ["must-determine-1"]}

    assert cli.ok("wait clear", runbook=runbook)["wait"] == {"on": "nothing"}
    assert cli.ok("status", runbook=runbook)["wait"] == {"on": "nothing"}
