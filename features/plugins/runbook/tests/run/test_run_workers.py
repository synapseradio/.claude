"""`worker spawn` and `worker report`: `command-line.md` sections 3.27 and 3.28."""

from pathlib import Path

import pytest

SPAWN = {"agent_type": "general-purpose", "model": "sonnet", "effort": "medium"}


def spawn(cli, runbook: Path, worker: str, agent_id: str = "a41c9") -> tuple[int, dict]:
    data = {"worker": worker, "agent_id": agent_id, **SPAWN}
    result = cli("worker spawn", data, runbook=runbook)
    return result.code, result.response


def report(cli, runbook: Path, worker: str, first_line: str) -> dict:
    return cli.ok("worker report", {"worker": worker, "first_line": first_line}, runbook=runbook)


def run_workers(cli, runbook: Path) -> list[dict]:
    return cli.ok("status", runbook=runbook)["run"]["workers"]


@pytest.fixture
def running(cli, coordinated: Path) -> Path:
    cli.ok("run start", runbook=coordinated)
    return coordinated


def test_worker_spawn_records_the_worker_as_running(cli, running: Path) -> None:
    outcome = spawn(cli, running, "palette-worker")
    assert outcome == (0, {"ok": True, "attempt": 1})
    assert run_workers(cli, running) == [
        {
            "worker": "palette-worker",
            "agent_type": "general-purpose",
            "agent_id": "a41c9",
            "attempt": 1,
            "status": "running",
        }
    ]


def test_a_start_after_a_blocked_report_uses_no_attempt(cli, running: Path) -> None:
    spawn(cli, running, "palette-worker")
    report(cli, running, "palette-worker", "blocked: does the fallback table keep bright black?")
    assert spawn(cli, running, "palette-worker", "b2") == (0, {"ok": True, "attempt": 1})


def test_a_start_after_a_failed_report_is_attempt_two(cli, running: Path) -> None:
    spawn(cli, running, "palette-worker")
    report(cli, running, "palette-worker", "the tests would not build")
    assert spawn(cli, running, "palette-worker", "b2") == (0, {"ok": True, "attempt": 2})


def test_a_start_after_a_second_failure_is_refused(cli, running: Path) -> None:
    spawn(cli, running, "palette-worker")
    report(cli, running, "palette-worker", "the tests would not build")
    spawn(cli, running, "palette-worker", "b2")
    report(cli, running, "palette-worker", "the tests still would not build")
    outcome = spawn(cli, running, "palette-worker", "c3")
    assert outcome == (
        1,
        {"ok": False, "reason": "attempts_spent", "worker": "palette-worker", "status": "failed"},
    )


def test_worker_spawn_before_the_run_starts_is_refused(cli, coordinated: Path) -> None:
    outcome = spawn(cli, coordinated, "palette-worker")
    assert outcome == (
        1,
        {"ok": False, "reason": "run_not_running", "run": "not_started"},
    )


def test_worker_spawn_of_an_unknown_worker_is_refused(cli, running: Path) -> None:
    outcome = spawn(cli, running, "swatch-worker")
    assert outcome == (
        1,
        {"ok": False, "reason": "worker_missing", "worker": "swatch-worker"},
    )


def test_worker_spawn_of_a_running_worker_is_refused(cli, running: Path) -> None:
    spawn(cli, running, "palette-worker")
    outcome = spawn(cli, running, "palette-worker", "b2")
    assert outcome == (
        1,
        {"ok": False, "reason": "worker_active", "worker": "palette-worker", "status": "running"},
    )


def test_worker_spawn_of_a_worker_whose_leaves_landed_is_refused(cli, running: Path, repo) -> None:
    spawn(cli, running, "palette-worker")
    base = repo.head()
    cli.ok(
        "unit land", {"unit": "palette", "base": base, "landed": repo.commit("p")}, runbook=running
    )
    assert run_workers(cli, running)[0]["status"] == "landed"
    outcome = spawn(cli, running, "palette-worker", "b2")
    assert outcome == (
        1,
        {"ok": False, "reason": "worker_active", "worker": "palette-worker", "status": "landed"},
    )


@pytest.mark.parametrize("first_line", ["", "blocked: which shade?"])
def test_worker_spawn_overlapping_a_running_or_blocked_worker_is_refused(
    cli, running: Path, first_line: str
) -> None:
    spawn(cli, running, "palette-worker")
    if first_line:
        report(cli, running, "palette-worker", first_line)
    outcome = spawn(cli, running, "legend-worker", "b2")
    assert outcome == (
        1,
        {
            "ok": False,
            "reason": "paths_overlap",
            "worker": "legend-worker",
            "other_worker": "palette-worker",
            "path": "src/meter/index.ts",
        },
    )


def test_a_blocked_report_stores_the_question(cli, running: Path) -> None:
    spawn(cli, running, "palette-worker")
    line = "blocked: does the fallback table keep bright black?"
    assert report(cli, running, "palette-worker", line) == {"ok": True, "status": "blocked"}
    entry = run_workers(cli, running)[0]
    assert (entry["status"], entry["question"]) == (
        "blocked",
        "does the fallback table keep bright black?",
    )


def test_a_failed_report_stores_the_line(cli, running: Path) -> None:
    spawn(cli, running, "palette-worker")
    line = "the tests would not build"
    assert report(cli, running, "palette-worker", line) == {"ok": True, "status": "failed"}
    entry = run_workers(cli, running)[0]
    assert (entry["status"], entry["reason"]) == ("failed", line)


def test_a_landed_report_leaves_the_worker_running(cli, running: Path) -> None:
    spawn(cli, running, "palette-worker")
    status = report(cli, running, "palette-worker", "landed 9d3e7aa feat(meter): add the palette")
    assert status == {"ok": True, "status": "running"}


@pytest.mark.parametrize(
    ("first_line", "status"),
    [("Bright black reads at 4.6 to 1.", "answered"), ("no report", "failed")],
)
def test_a_researcher_report_answers_unless_there_is_none(
    cli, running: Path, first_line: str, status: str
) -> None:
    spawn(cli, running, "contrast-reader")
    assert report(cli, running, "contrast-reader", first_line) == {"ok": True, "status": status}


def test_worker_report_before_the_run_starts_is_refused(cli, coordinated: Path) -> None:
    result = cli(
        "worker report", {"worker": "palette-worker", "first_line": "x"}, runbook=coordinated
    )
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "run_not_live", "run": "not_started"},
    )


def test_worker_report_of_a_worker_not_started_is_refused(cli, running: Path) -> None:
    result = cli("worker report", {"worker": "palette-worker", "first_line": "x"}, runbook=running)
    assert (result.code, result.response) == (
        1,
        {
            "ok": False,
            "reason": "worker_not_reporting",
            "worker": "palette-worker",
            "status": "not_spawned",
        },
    )


def test_worker_report_of_a_failed_worker_is_refused(cli, running: Path) -> None:
    spawn(cli, running, "palette-worker")
    report(cli, running, "palette-worker", "the tests would not build")
    result = cli("worker report", {"worker": "palette-worker", "first_line": "x"}, runbook=running)
    assert (result.code, result.response) == (
        1,
        {
            "ok": False,
            "reason": "worker_not_reporting",
            "worker": "palette-worker",
            "status": "failed",
        },
    )
