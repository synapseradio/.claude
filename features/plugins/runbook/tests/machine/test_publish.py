"""`publish`, `approve`, and `reopen`: `command-line.md` sections 3.7, 3.9, 3.10, and 1.4."""

import hashlib
import json
import os
from pathlib import Path

import pytest
from machine_plans import BRIEF_PLAN


def at_exit(cli, runbook: Path) -> Path:
    cli.set_stage(runbook, "planning", **{"pass": "exit"})
    return runbook


def mode_file(cli) -> Path:
    path = cli.home / ".claude/plans/quiet-otter.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def publish(cli, runbook: Path) -> Path:
    path = mode_file(cli)
    cli.ok("publish", {"plan_mode_file": str(path)}, runbook=runbook)
    return path


def refused(cli, command: str, runbook: Path, data: dict | None = None) -> tuple[int, dict]:
    result = cli(command, data, runbook=runbook)
    return result.code, result.response


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_publish_copies_the_plan_and_records_its_hash(cli, brief: Path) -> None:
    at_exit(cli, brief)
    path = mode_file(cli)
    response = cli.ok("publish", {"plan_mode_file": str(path)}, runbook=brief)
    plan = (brief / "plan.md").read_bytes()
    assert path.read_bytes() == plan
    assert response == {"ok": True, "sha256": sha(plan), "held_sha256": None}
    status = cli.ok("status", runbook=brief)
    assert (status["stage"], status["published"]) == (
        "published",
        {"plan_mode_file": str(path), "current": True},
    )


def test_publish_hashes_the_files_of_units_that_hold_units(cli, plans, brief: Path) -> None:
    plans.unit(brief, "theme", ["src/meter/theme.ts"])
    plans.unit(brief, "tint", ["src/meter/theme.ts"], parent="theme")
    plans.worker(brief, "meter-worker", ["palette", "legend", "theme"])
    at_exit(cli, brief)
    response = cli.ok("publish", {"plan_mode_file": str(mode_file(cli))}, runbook=brief)
    assert response["held_sha256"] == sha((brief / "units/theme/unit.md").read_bytes())


def test_publish_onto_a_file_already_holding_the_plan_writes_nothing(cli, brief: Path) -> None:
    at_exit(cli, brief)
    path = publish(cli, brief)
    cli.set_stage(brief, "planning", **{"pass": "exit"})
    os.utime(path, ns=(1_000_000_000, 1_000_000_000))
    response = cli.ok("publish", {"plan_mode_file": str(path)}, runbook=brief)
    assert response["sha256"] == sha(path.read_bytes())
    assert path.stat().st_mtime_ns == 1_000_000_000


def test_publish_away_from_exit_is_refused(cli, brief: Path) -> None:
    cli.set_stage(brief, "planning", **{"pass": "verify"})
    data = {"plan_mode_file": str(mode_file(cli))}
    assert refused(cli, "publish", brief, data) == (
        1,
        {"ok": False, "reason": "not_at_exit", "stage": "planning", "pass": "verify"},
    )


def test_publish_with_an_open_record_is_refused(cli, brief: Path) -> None:
    at_exit(cli, brief)
    cli.ok("record add", {"kind": "must-determine", "text": "d"}, runbook=brief)
    data = {"plan_mode_file": str(mode_file(cli))}
    assert refused(cli, "publish", brief, data) == (
        1,
        {"ok": False, "reason": "open_records", "records": ["must-determine-1"]},
    )


def test_publish_of_a_plan_that_does_not_validate_is_refused(cli, brief: Path) -> None:
    at_exit(cli, brief)
    cli.ok("record add", {"kind": "story", "text": "x", "done_when": "y"}, runbook=brief)
    code, response = refused(cli, "publish", brief, {"plan_mode_file": str(mode_file(cli))})
    assert (code, response["reason"]) == (1, "validation_problems")
    assert response["problems"] == [
        {"code": "record_field_missing", "id": "story-2", "field": "check"}
    ]


def test_publish_to_a_path_it_cannot_write_is_refused(cli, brief: Path) -> None:
    at_exit(cli, brief)
    blocker = cli.root / "plans"
    blocker.write_text("a file where a directory should be")
    path = blocker / "quiet-otter.md"
    assert refused(cli, "publish", brief, {"plan_mode_file": str(path)}) == (
        3,
        {"ok": False, "reason": "path_unwritable", "path": str(path)},
    )
    assert cli.ok("status", runbook=brief)["stage"] == "planning"


def test_publish_to_a_relative_path_is_malformed(cli, brief: Path) -> None:
    at_exit(cli, brief)
    assert refused(cli, "publish", brief, {"plan_mode_file": "plans/quiet-otter.md"}) == (
        2,
        {"ok": False, "reason": "field_invalid", "field": "plan_mode_file"},
    )


def test_approve_opens_the_run_of_the_published_plan(cli, brief: Path) -> None:
    at_exit(cli, brief)
    publish(cli, brief)
    assert cli.ok("approve", runbook=brief) == {"ok": True, "worked_by": "coordinator"}
    status = cli.ok("status", runbook=brief)
    assert (status["stage"], status["run"]) == ("approved", {"state": "not_started"})


def test_approve_before_publish_is_refused(cli, brief: Path) -> None:
    assert refused(cli, "approve", brief) == (
        1,
        {"ok": False, "reason": "not_published", "stage": "planning"},
    )


def test_approve_of_a_changed_plan_is_refused(cli, brief: Path) -> None:
    at_exit(cli, brief)
    publish(cli, brief)
    cli.ok("plan set", {"goal": "The meter draws in truecolor alone."}, runbook=brief)
    assert refused(cli, "approve", brief) == (1, {"ok": False, "reason": "plan_changed"})


def test_approve_after_a_held_units_file_changed_is_refused(cli, plans, brief: Path) -> None:
    plans.unit(brief, "theme", ["src/meter/theme.ts"])
    plans.unit(brief, "tint", ["src/meter/theme.ts"], parent="theme")
    plans.worker(brief, "meter-worker", ["palette", "legend", "theme"])
    at_exit(cli, brief)
    publish(cli, brief)
    held = brief / "units/theme/unit.md"
    held.write_bytes(held.read_bytes() + b"\nedited\n")
    assert refused(cli, "approve", brief) == (1, {"ok": False, "reason": "plan_changed"})


@pytest.mark.parametrize("change", ["edit", "delete"])
def test_approve_after_the_plan_mode_file_changed_is_refused(cli, brief: Path, change: str) -> None:
    at_exit(cli, brief)
    path = publish(cli, brief)
    if change == "edit":
        path.write_text("a plan someone else wrote\n")
    else:
        path.unlink()
    assert refused(cli, "approve", brief) == (
        1,
        {"ok": False, "reason": "plan_mode_file_changed", "path": str(path)},
    )


def test_approve_with_an_open_record_is_refused(cli, brief: Path) -> None:
    at_exit(cli, brief)
    publish(cli, brief)
    state = cli.state(brief)
    state["records"].append(
        {"kind": "must-verify", "id": "must-verify-1", "text": "v", "check": "c", "status": "open"}
    )
    (brief / "state.json").write_text(json.dumps(state))
    assert refused(cli, "approve", brief) == (
        1,
        {"ok": False, "reason": "open_records", "records": ["must-verify-1"]},
    )


def test_approve_without_a_unit_is_refused(cli, plans, runbook: Path) -> None:
    cli.ok("plan set", BRIEF_PLAN, runbook=runbook)
    at_exit(cli, runbook)
    publish(cli, runbook)
    assert refused(cli, "approve", runbook) == (1, {"ok": False, "reason": "no_unit"})


def approved(cli, runbook: Path) -> Path:
    at_exit(cli, runbook)
    publish(cli, runbook)
    cli.ok("approve", runbook=runbook)
    return runbook


@pytest.mark.parametrize(
    ("command", "data"),
    [
        ("record add", {"kind": "decision", "text": "t", "source": "said"}),
        ("plan set", {"goal": "another goal"}),
        ("pass move", {"to": "align"}),
    ],
)
def test_a_write_to_an_approved_plan_is_refused(cli, brief: Path, command: str, data: dict) -> None:
    approved(cli, brief)
    assert refused(cli, command, brief, data) == (
        1,
        {"ok": False, "reason": "stage_closed", "stage": "approved"},
    )


def test_reopen_returns_an_approved_plan_to_settle(cli, brief: Path) -> None:
    approved(cli, brief)
    assert cli.ok("reopen", runbook=brief) == {"ok": True}
    status = cli.ok("status", runbook=brief)
    assert (status["stage"], status["pass"], status["wait"], status["run"]) == (
        "planning",
        "settle",
        {"on": "nothing"},
        {"state": "not_approved"},
    )
    assert cli.ok("pass move", {"to": "align"}, runbook=brief)["from"] == "settle"


@pytest.mark.parametrize(
    "run", [{"state": "done"}, {"state": "stopped", "why": "a contract changed"}]
)
def test_reopen_keeps_a_finished_run(cli, brief: Path, run: dict) -> None:
    approved(cli, brief)
    cli.set_state(brief, run=run)
    cli.ok("reopen", runbook=brief)
    assert cli.ok("status", runbook=brief)["run"] == run


@pytest.mark.parametrize("stage", ["planning", "published"])
def test_reopen_of_an_open_stage_is_refused(cli, runbook: Path, stage: str) -> None:
    cli.set_stage(runbook, stage)
    assert refused(cli, "reopen", runbook) == (
        1,
        {"ok": False, "reason": "not_closed", "stage": stage},
    )


@pytest.mark.parametrize("state", ["running", "finishing"])
def test_reopen_during_a_live_run_is_refused(cli, brief: Path, state: str) -> None:
    approved(cli, brief)
    cli.set_state(brief, run={"state": state, "wave": 1, "workers": []})
    assert refused(cli, "reopen", brief) == (
        1,
        {"ok": False, "reason": "run_live", "run": state},
    )
    assert cli.ok("status", runbook=brief)["stage"] == "approved"
