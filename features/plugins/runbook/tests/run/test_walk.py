"""Two plans walked from `open` to `run finish`, each call a process with JSON on stdin."""

import re
from pathlib import Path

CHECK = {
    "story": "story-1",
    "command": "bun test src/meter/palette.test.ts",
    "result": "passed",
    "detail": "12 pass, 0 fail",
}
SPAWN = {"agent_type": "general-purpose", "model": "sonnet", "effort": "medium"}


def logged_kinds(runbook: Path) -> list[str]:
    log = (runbook / "logs/coordinator-log.md").read_text()
    return re.findall(r"^- \S+ ([a-z-]+):", log, flags=re.MULTILINE)


def test_a_plan_the_session_works_itself_runs_to_done(cli, plans, runbook: Path, repo) -> None:
    plans.session(runbook)
    assert cli.ok("status", runbook=runbook)["worked_by"] == "session"
    assert cli.ok("run start", runbook=runbook)["waves"] == [["palette"]]
    base = repo.head()
    landed = repo.commit("feat(meter): add the palette module")
    cli.ok("unit land", {"unit": "palette", "base": base, "landed": landed}, runbook=runbook)
    cli.ok("run check", CHECK, runbook=runbook)
    assert cli.ok("wave end", {"wave": 1}, runbook=runbook)["run"] == "finishing"
    cli.ok("run finish", runbook=runbook)

    status = cli.ok("status", runbook=runbook)
    assert status["run"]["state"] == "done"
    assert [unit["landed"] for unit in status["units"]] == [True]
    assert logged_kinds(runbook) == ["run-start", "landed", "check", "wave-end", "run-finish"]


def test_a_coordinated_plan_runs_two_waves_to_done(cli, plans, runbook: Path, repo) -> None:
    plans.coordinated(runbook)
    assert cli.ok("status", runbook=runbook)["worked_by"] == "coordinator"
    assert cli.ok("run start", runbook=runbook)["waves"] == [["palette"], ["legend"]]

    def spawn(worker: str, agent_id: str) -> int:
        data = {"worker": worker, "agent_id": agent_id, **SPAWN}
        return cli.ok("worker spawn", data, runbook=runbook)["attempt"]

    def report(worker: str, first_line: str) -> str:
        data = {"worker": worker, "first_line": first_line}
        return cli.ok("worker report", data, runbook=runbook)["status"]

    def lands(worker: str, unit: str) -> None:
        base = repo.head()
        landed = repo.commit(f"feat(meter): add the {unit}")
        assert report(worker, f"landed {landed} feat(meter): add the {unit}") == "running"
        cli.ok("unit land", {"unit": unit, "base": base, "landed": landed}, runbook=runbook)

    assert spawn("contrast-reader", "r1") == 1
    assert spawn("palette-worker", "p1") == 1
    assert report("palette-worker", "blocked: does the fallback table keep bright black?") == (
        "blocked"
    )
    assert spawn("palette-worker", "p2") == 1
    assert report("contrast-reader", "Bright black reads at 4.6 to 1.") == "answered"
    lands("palette-worker", "palette")
    assert cli.ok("wave end", {"wave": 1}, runbook=runbook) == {
        "ok": True,
        "run": "running",
        "wave": 2,
    }

    assert spawn("legend-worker", "l1") == 1
    assert report("legend-worker", "the legend test would not build") == "failed"
    assert spawn("legend-worker", "l2") == 2
    lands("legend-worker", "legend")
    assert cli.ok("wave end", {"wave": 2}, runbook=runbook)["run"] == "finishing"
    cli.ok("run check", CHECK, runbook=runbook)
    cli.ok("run finish", runbook=runbook)

    status = cli.ok("status", runbook=runbook)
    assert status["run"]["state"] == "done"
    assert {unit["name"]: unit["landed"] for unit in status["units"]} == {
        "palette": True,
        "legend": True,
    }
    assert logged_kinds(runbook) == [
        "run-start",
        "spawn",
        "spawn",
        "report",
        "spawn",
        "report",
        "report",
        "landed",
        "wave-end",
        "spawn",
        "report",
        "spawn",
        "report",
        "landed",
        "wave-end",
        "check",
        "run-finish",
    ]
