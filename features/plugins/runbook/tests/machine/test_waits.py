"""`wait set` and `wait clear`: `command-line.md` section 3.6."""

from pathlib import Path

import pytest


def test_a_wait_on_an_answer_stores_the_open_must_determine_records(cli, runbook: Path) -> None:
    cli.ok("record add", {"kind": "must-determine", "text": "d"}, runbook=runbook)
    stored = {"on": "answer", "from": "user", "records": ["must-determine-1"]}
    assert cli.ok("wait set", {"on": "answer", "from": "user"}, runbook=runbook) == {
        "ok": True,
        "wait": stored,
    }
    assert cli.ok("status", runbook=runbook)["wait"] == stored


def test_a_wait_on_a_delegate_is_stored(cli, runbook: Path) -> None:
    cli.ok("wait set", {"on": "delegate", "note": "reads src/meter"}, runbook=runbook)
    assert cli.ok("status", runbook=runbook)["wait"] == {
        "on": "delegate",
        "note": "reads src/meter",
    }


def test_a_wait_on_a_mission_names_a_side_record(cli, runbook: Path) -> None:
    cli.ok("record add", {"kind": "side", "text": "fix the lint"}, runbook=runbook)
    assert cli.ok("wait set", {"on": "mission", "record": "side-1"}, runbook=runbook) == {
        "ok": True,
        "wait": {"on": "mission", "record": "side-1"},
    }


@pytest.mark.parametrize("record", ["side-1", "intent-1"])
def test_a_wait_on_a_mission_without_its_side_record_is_refused(
    cli, runbook: Path, record: str
) -> None:
    cli.ok("record add", {"kind": "intent", "text": "i"}, runbook=runbook)
    result = cli("wait set", {"on": "mission", "record": record}, runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "record_missing", "id": record},
    )
    assert cli.ok("status", runbook=runbook)["wait"] == {"on": "nothing"}


def test_a_field_of_another_form_is_unknown(cli, runbook: Path) -> None:
    result = cli("wait set", {"on": "delegate", "note": "n", "from": "user"}, runbook=runbook)
    assert (result.code, result.response) == (
        2,
        {"ok": False, "reason": "field_unknown", "field": "from"},
    )


def test_a_new_wait_replaces_the_stored_one_and_clear_empties_it(cli, runbook: Path) -> None:
    cli.ok("wait set", {"on": "delegate", "note": "first"}, runbook=runbook)
    cli.ok("wait set", {"on": "delegate", "note": "second"}, runbook=runbook)
    assert cli.ok("status", runbook=runbook)["wait"] == {"on": "delegate", "note": "second"}
    assert cli.ok("wait clear", runbook=runbook) == {"ok": True, "wait": {"on": "nothing"}}
    assert cli.ok("status", runbook=runbook)["wait"] == {"on": "nothing"}


@pytest.mark.parametrize("stage", ["published", "approved"])
@pytest.mark.parametrize(
    ("command", "data"), [("wait set", {"on": "delegate", "note": "n"}), ("wait clear", None)]
)
def test_a_wait_outside_planning_is_refused(
    cli, runbook: Path, stage: str, command: str, data: dict | None
) -> None:
    cli.set_stage(runbook, stage)
    result = cli(command, data, runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "not_planning", "stage": stage},
    )
