"""`run start`, `run check`, `wave end`, `run finish`, and `run stop`: `command-line.md` 3.21 to 3.26."""

from pathlib import Path

PASSED = {
    "story": "story-1",
    "command": "bun test src/meter/palette.test.ts",
    "result": "passed",
    "detail": "12 pass, 0 fail",
}


def refused(cli, command: str, runbook: Path, data: dict | None = None) -> tuple[int, dict]:
    result = cli(command, data, runbook=runbook)
    return result.code, result.response


def run_of(cli, runbook: Path) -> dict:
    return cli.ok("status", runbook=runbook)["run"]


def land(cli, runbook: Path, repo, unit: str) -> None:
    base = repo.head()
    cli.ok("unit land", {"unit": unit, "base": base, "landed": repo.commit(unit)}, runbook=runbook)


def test_run_start_opens_wave_one_with_the_waves_of_leaves(cli, coordinated: Path) -> None:
    assert cli.ok("run start", runbook=coordinated) == {
        "ok": True,
        "wave": 1,
        "waves": [["palette"], ["legend"]],
    }
    assert run_of(cli, coordinated) == {"state": "running", "wave": 1, "workers": []}


def test_a_second_run_start_is_refused(cli, coordinated: Path) -> None:
    cli.ok("run start", runbook=coordinated)
    assert refused(cli, "run start", coordinated) == (
        1,
        {"ok": False, "reason": "run_not_startable", "run": "running"},
    )


def test_run_start_before_approval_is_refused(cli, plans, runbook: Path) -> None:
    plans.session_filled(runbook)
    assert refused(cli, "run start", runbook) == (
        1,
        {"ok": False, "reason": "run_not_startable", "run": "not_approved"},
    )


def test_run_check_logs_the_check(cli, coordinated: Path) -> None:
    cli.ok("run start", runbook=coordinated)
    assert cli.ok("run check", PASSED, runbook=coordinated) == {"ok": True}
    log = (coordinated / "logs/coordinator-log.md").read_text()
    assert "check" in log
    assert "bun test src/meter/palette.test.ts" in log


def test_run_check_before_the_run_starts_is_refused(cli, coordinated: Path) -> None:
    assert refused(cli, "run check", coordinated, PASSED) == (
        1,
        {"ok": False, "reason": "run_not_live", "run": "not_started"},
    )


def test_run_check_naming_no_story_is_refused(cli, coordinated: Path) -> None:
    cli.ok("run start", runbook=coordinated)
    assert refused(cli, "run check", coordinated, {**PASSED, "story": "intent-1"}) == (
        1,
        {"ok": False, "reason": "record_missing", "id": "intent-1"},
    )


def test_wave_end_opens_the_next_wave_then_finishing(cli, coordinated: Path, repo) -> None:
    cli.ok("run start", runbook=coordinated)
    land(cli, coordinated, repo, "palette")
    assert cli.ok("wave end", {"wave": 1}, runbook=coordinated) == {
        "ok": True,
        "run": "running",
        "wave": 2,
    }
    land(cli, coordinated, repo, "legend")
    assert cli.ok("wave end", {"wave": 2}, runbook=coordinated) == {"ok": True, "run": "finishing"}
    assert run_of(cli, coordinated)["state"] == "finishing"


def test_wave_end_in_a_session_plan_asks_no_landing(cli, session: Path) -> None:
    cli.ok("run start", runbook=session)
    assert cli.ok("wave end", {"wave": 1}, runbook=session) == {"ok": True, "run": "finishing"}


def test_wave_end_before_the_run_starts_is_refused(cli, coordinated: Path) -> None:
    assert refused(cli, "wave end", coordinated, {"wave": 1}) == (
        1,
        {"ok": False, "reason": "run_not_running", "run": "not_started"},
    )


def test_wave_end_of_another_wave_is_refused(cli, coordinated: Path) -> None:
    cli.ok("run start", runbook=coordinated)
    assert refused(cli, "wave end", coordinated, {"wave": 2}) == (
        1,
        {"ok": False, "reason": "wave_mismatch", "wave": 1},
    )


def test_wave_end_with_an_unlanded_leaf_and_a_running_researcher_is_refused(
    cli, coordinated: Path
) -> None:
    cli.ok("run start", runbook=coordinated)
    spawn = {"agent_type": "general-purpose", "agent_id": "a1", "model": "sonnet", "effort": "low"}
    cli.ok("worker spawn", {"worker": "contrast-reader", **spawn}, runbook=coordinated)
    assert refused(cli, "wave end", coordinated, {"wave": 1}) == (
        1,
        {
            "ok": False,
            "reason": "units_not_landed",
            "units": ["palette"],
            "workers": ["contrast-reader"],
        },
    )


def test_run_finish_closes_a_finishing_run_whose_stories_passed(cli, session: Path) -> None:
    cli.ok("run start", runbook=session)
    cli.ok("run check", PASSED, runbook=session)
    cli.ok("wave end", {"wave": 1}, runbook=session)
    assert cli.ok("run finish", runbook=session) == {"ok": True}
    assert run_of(cli, session)["state"] == "done"


def test_run_finish_while_running_is_refused(cli, session: Path) -> None:
    cli.ok("run start", runbook=session)
    assert refused(cli, "run finish", session) == (
        1,
        {"ok": False, "reason": "run_not_finishing", "run": "running", "wave": 1},
    )


def test_run_finish_with_a_story_whose_newest_check_failed_is_refused(cli, session: Path) -> None:
    cli.ok("run start", runbook=session)
    cli.ok("wave end", {"wave": 1}, runbook=session)
    unchecked = (1, {"ok": False, "reason": "stories_unchecked", "records": ["story-1"]})
    assert refused(cli, "run finish", session) == unchecked
    cli.ok("run check", PASSED, runbook=session)
    cli.ok("run check", {**PASSED, "result": "failed", "detail": "1 fail"}, runbook=session)
    assert refused(cli, "run finish", session) == unchecked


def test_run_stop_stops_the_run_with_why(cli, coordinated: Path) -> None:
    cli.ok("run start", runbook=coordinated)
    why = "The palette contract cannot hold; the plan reopens."
    assert cli.ok("run stop", {"why": why}, runbook=coordinated) == {"ok": True}
    assert run_of(cli, coordinated) == {"state": "stopped", "why": why}


def test_run_stop_of_a_stopped_run_is_refused(cli, coordinated: Path) -> None:
    cli.ok("run stop", {"why": "the plan reopens"}, runbook=coordinated)
    assert refused(cli, "run stop", coordinated, {"why": "again"}) == (
        1,
        {"ok": False, "reason": "run_not_stoppable", "run": "stopped"},
    )
