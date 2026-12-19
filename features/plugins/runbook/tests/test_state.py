"""Tests for the runbook CLI's state file, entry point, and the init, status, and adopt commands.

Expected values come from the design of the CLI and its state file: section 1.2
for the state's shape, 1.4 for `worked_by`, 2.2 and 2.3 for the command set, and
section 5 for adopt. Run with `make test ARGS=features/plugins/runbook/tests`.
"""

import hashlib
import json
from pathlib import Path

import pytest
from conftest import set_state, state_of

STATE_KEYS = {
    "schema", "runbook", "plan_name", "parent", "repo", "planning", "readiness", "waves",
    "files", "artifacts", "subplans", "run", "landings", "events", "views", "adopted_from",
}  # fmt: skip
COMMANDS = (
    "init", "status", "adopt", "show", "read", "put", "edit", "pass", "line add", "line set",
    "line drop", "waves", "tools", "plan new", "file new", "next", "lint", "publish", "check",
    "return", "approve", "handover", "run start", "run finish", "run stop", "log", "land",
)  # fmt: skip


def unit(name: str) -> dict:
    return {"kind": "unit", "id": name, "changes": "c", "owns": [f"{name}.py"],
            "provides": [], "consumes": [], "waits": []}  # fmt: skip


def report(result) -> dict:
    assert result.returncode in (0, 1), result.stderr
    return json.loads(result.stdout.splitlines()[0])


def test_init_in_a_git_repository_writes_the_state_at_pass_align(cli, runbook_dir: Path) -> None:
    state = state_of(runbook_dir)

    assert set(state) == STATE_KEYS
    assert state["schema"] == 1
    assert state["runbook"] == str(runbook_dir)
    assert state["planning"]["stage"] == "planning"
    assert state["planning"]["pass"] == "align"
    assert state["planning"]["waits"] == {"on": "nothing"}
    assert state["run"] == {"state": "not_approved"}
    repo = cli.root / "repo"
    assert state["repo"]["trunk"] == "trunk"
    assert state["repo"]["base_sha"] == cli.git(repo, "rev-parse", "HEAD")
    status = report(cli("status", "--runbook", str(runbook_dir)))
    assert status["design_artifacts"] == [str(runbook_dir / "artifacts/readiness.md")]
    assert status["views_edited"] == []


def test_init_outside_git_records_no_repository(cli) -> None:
    result = cli("init", "--plan-name", "x", "--home", "{data}/rb", "--data", str(cli.data))

    assert result.returncode == 0, result.stderr
    assert state_of(cli.data / "rb")["repo"] is None


def test_init_parent_records_the_child_as_an_out_subplan(cli, runbook_dir: Path) -> None:
    result = cli("init", "--parent", str(runbook_dir), "--plan-name", "child")

    assert result.returncode == 0, result.stderr
    child = runbook_dir / "subplans/child.runbook"
    assert state_of(runbook_dir)["subplans"] == [
        {"name": "child", "runbook": str(child), "status": "out"}
    ]
    assert state_of(child)["parent"] == str(runbook_dir)
    assert report(result)["parent"] == str(runbook_dir)


def test_init_parent_on_a_run_book_without_state_exits_4_naming_adopt(cli, runbook_dir) -> None:
    (runbook_dir / "state.json").unlink()

    result = cli("init", "--parent", str(runbook_dir), "--plan-name", "child")

    assert result.returncode == 4
    assert "runbook adopt --runbook" in result.stderr
    assert not (runbook_dir / "subplans").exists()


@pytest.mark.parametrize(
    ("units", "subplans", "expected"),
    [(0, 0, "undecided"), (1, 0, "session"), (2, 0, "coordinator"), (1, 1, "coordinator")],
)
def test_status_derives_who_works_the_plan_from_unit_records_and_subplans(
    cli, runbook_dir: Path, units: int, subplans: int, expected: str
) -> None:
    set_state(
        runbook_dir,
        readiness=[unit(f"u{n}") for n in range(units)],
        subplans=[{"name": f"s{n}", "runbook": "/x", "status": "out"} for n in range(subplans)],
    )

    status = report(cli("status", "--runbook", str(runbook_dir)))

    assert status["worked_by"] == expected


def test_a_unit_standing_for_a_subplan_leaves_the_plan_to_a_coordinator(cli, runbook_dir) -> None:
    set_state(
        runbook_dir,
        readiness=[unit("child")],
        subplans=[{"name": "child", "runbook": "/x", "status": "out"}],
    )

    status = report(cli("status", "--runbook", str(runbook_dir)))

    assert status["worked_by"] == "coordinator"
    assert status["worked_by_source"] == "unit records"


def test_status_on_a_run_book_without_state_reports_by_its_worker_files(cli, runbook_dir) -> None:
    (runbook_dir / "state.json").unlink()
    (runbook_dir / "lane-a.md").write_text("worker")

    status = report(cli("status", "--runbook", str(runbook_dir)))

    assert status["worked_by"] == "coordinator"
    assert status["worked_by_source"] == "worker files"


def test_status_names_a_hand_edited_view(cli, runbook_dir: Path) -> None:
    readiness = runbook_dir / "artifacts/readiness.md"
    readiness.write_text(readiness.read_text() + "- known: added by hand\n")

    status = report(cli("status", "--runbook", str(runbook_dir)))

    assert status["views_edited"] == [str(readiness)]


LEGACY_READINESS = """- pass: gather | nothing
- intent: fix it | confirmed by the user
- contract: api | fixed | between a and b
- unit: a | changes a | owns: a.py | provides: api | consumes: none | waits: none
- unit: b | changes b | owns: b.py | provides: none | consumes: api | waits: a (the api, typed)
- file: lane-a.md | reader: worker-a
"""


def test_adopt_adds_state_json_and_leaves_every_other_file_as_it_was(cli) -> None:
    runbook = cli.root / "old.runbook"
    (runbook / "artifacts").mkdir(parents=True)
    (runbook / "subplans/sub.runbook").mkdir(parents=True)
    (runbook / "artifacts/readiness.md").write_text(LEGACY_READINESS)
    (runbook / "lane-a.md").write_text("worker a")
    (runbook / "subplans/sub.runbook/plan.md").write_text("sub plan")
    before = {p: hashlib.sha256(p.read_bytes()).digest() for p in runbook.rglob("*") if p.is_file()}

    result = cli("adopt", "--runbook", str(runbook))
    again = cli("adopt", "--runbook", str(runbook))

    assert result.returncode == 0, result.stderr
    after = {p: hashlib.sha256(p.read_bytes()).digest() for p in runbook.rglob("*") if p.is_file()}
    assert set(after) - set(before) == {runbook / "state.json"}
    assert {p: after[p] for p in before} == before
    parsed = report(result)["parsed"]
    assert parsed == {"pass": "gather", "units": 2, "contracts": 1, "files": 1, "subplans": 1}
    state = state_of(runbook)
    b = next(line for line in state["readiness"] if line["id"] == "b")
    assert b["waits"] == [{"unit": "a", "needs": "the api, typed"}]
    assert state["adopted_from"] == {"pass_line": "- pass: gather | nothing"}
    assert again.returncode == 1
    status = report(cli("status", "--runbook", str(runbook)))
    assert status["worked_by"] == "coordinator"
    assert status["views_edited"] == []


@pytest.mark.parametrize("name", COMMANDS)
def test_every_command_prints_help_and_exits_0(cli, name: str) -> None:
    result = cli(*name.split(), "--help")

    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("usage:")


def test_every_flag_of_every_command_has_a_help_string(cli) -> None:
    import sys

    sys.path.insert(0, str(cli.skill / "scripts"))
    try:
        import runbook

        parser = runbook.build_parser()
    finally:
        sys.path.pop(0)
    missing = []
    stack = [parser]
    while stack:
        current = stack.pop()
        for action in current._actions:
            if action.choices and isinstance(action.choices, dict):
                stack.extend(action.choices.values())
            elif action.option_strings and not action.help:
                missing.append(f"{current.prog} {action.option_strings[0]}")
    assert missing == []
