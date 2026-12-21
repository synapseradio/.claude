"""A run, from its start to done: one session, a coordinator's workers, a stop, and a landing."""

from pathlib import Path

from conftest import Cli
from plans import COORDINATED, SESSION


def story_id(cli: Cli, runbook: Path) -> str:
    stories = [r for r in cli.ok("record list", runbook=runbook)["records"] if r["kind"] == "story"]
    return stories[0]["id"]


def test_session_finishes_its_plan_once_its_unit_landed_and_its_story_checked(cli: Cli) -> None:
    runbook = cli.approved(SESSION)
    story = story_id(cli, runbook)
    base = cli.git(cli.repo, "rev-parse", "HEAD")

    assert cli.ok("run start", runbook=runbook)["wave"] == 1
    landed = cli.commit("Build the palette")
    cli.ok("unit land", {"unit": "palette", "base": base, "landed": landed}, runbook=runbook)
    cli.ok("wave end", {"wave": 1}, runbook=runbook)

    code, response = cli.refused("run finish", runbook=runbook)
    assert (code, response["reason"]) == (1, "stories_unchecked")

    check = {"story": story, "command": "bun test", "result": "passed", "detail": "0 fail"}
    cli.ok("run check", check, runbook=runbook)
    cli.ok("run finish", runbook=runbook)
    done = cli.ok("status", runbook=runbook)
    assert done["run"]["state"] == "done"
    assert {u["name"]: u["landed"] for u in done["units"]}["palette"] is True


def spawn(cli: Cli, runbook: Path, worker: str) -> dict:
    data = {
        "worker": worker,
        "agent_type": "general-purpose",
        "agent_id": f"{worker}-agent",
        "model": "sonnet",
        "effort": "medium",
    }
    return cli.ok("worker spawn", data, runbook=runbook)


def workers_by_name(cli: Cli, runbook: Path) -> dict[str, dict]:
    return {w["worker"]: w for w in cli.ok("status", runbook=runbook)["run"]["workers"]}


def test_coordinator_runs_blocked_and_failed_workers_through_two_waves(cli: Cli) -> None:
    runbook = cli.approved(COORDINATED)
    story = story_id(cli, runbook)
    base = cli.git(cli.repo, "rev-parse", "HEAD")

    started = cli.ok("run start", runbook=runbook)
    assert started["waves"] == [["palette"], ["legend"]]

    spawn(cli, runbook, "palette-worker")
    spawn(cli, runbook, "contrast-reader")
    cli.ok(
        "worker report",
        {"worker": "contrast-reader", "first_line": "bright black reads dim"},
        runbook=runbook,
    )
    ask = "blocked: does the fallback table keep bright black?"
    cli.ok("worker report", {"worker": "palette-worker", "first_line": ask}, runbook=runbook)
    assert workers_by_name(cli, runbook)["palette-worker"]["status"] == "blocked"
    code, response = cli.refused("wave end", {"wave": 1}, runbook=runbook)
    assert (code, response["reason"], response["units"]) == (1, "units_not_landed", ["palette"])

    assert spawn(cli, runbook, "palette-worker")["attempt"] == 1
    palette = cli.commit("Build the palette")
    cli.ok("unit land", {"unit": "palette", "base": base, "landed": palette}, runbook=runbook)
    assert cli.ok("wave end", {"wave": 1}, runbook=runbook) == {
        "ok": True,
        "run": "running",
        "wave": 2,
    }

    spawn(cli, runbook, "legend-worker")
    cli.ok("worker report", {"worker": "legend-worker", "first_line": "no report"}, runbook=runbook)
    assert workers_by_name(cli, runbook)["legend-worker"]["status"] == "failed"
    assert spawn(cli, runbook, "legend-worker")["attempt"] == 2
    legend = cli.commit("Colour the legend")
    cli.ok("unit land", {"unit": "legend", "base": palette, "landed": legend}, runbook=runbook)
    assert workers_by_name(cli, runbook)["legend-worker"]["status"] == "landed"
    assert cli.ok("wave end", {"wave": 2}, runbook=runbook) == {"ok": True, "run": "finishing"}

    check = {"story": story, "command": "bun test", "result": "passed", "detail": "0 fail"}
    cli.ok("run check", check, runbook=runbook)
    cli.ok("run finish", runbook=runbook)
    assert cli.ok("status", runbook=runbook)["run"]["state"] == "done"
    landed = {u["name"]: u["landed"] for u in cli.ok("status", runbook=runbook)["units"]}
    assert (landed["palette"], landed["legend"]) == (True, True)


def test_stopped_plan_is_changed_and_approved_again_with_its_landing_kept(cli: Cli) -> None:
    runbook = cli.approved(COORDINATED)
    base = cli.git(cli.repo, "rev-parse", "HEAD")
    cli.ok("run start", runbook=runbook)
    palette = cli.commit("Build the palette")
    cli.ok("unit land", {"unit": "palette", "base": base, "landed": palette}, runbook=runbook)

    change = {
        "id": "legend",
        "changes": "Colours the legend rows from the palette's sixteen entries.",
    }
    assert cli.refused("reopen", runbook=runbook)[1]["reason"] == "run_live"
    why = "The palette contract cannot hold; the plan reopens."
    cli.ok("run stop", {"why": why}, runbook=runbook)
    assert cli.ok("status", runbook=runbook)["run"] == {"state": "stopped", "why": why}
    assert cli.refused("record set", change, runbook=runbook)[1]["reason"] == "stage_closed"

    cli.ok("reopen", runbook=runbook)
    cli.ok("record set", change, runbook=runbook)
    for to in ("write", "verify", "exit"):
        cli.ok("pass move", {"to": to}, runbook=runbook)
    cli.ok("publish", {"plan_mode_file": str(cli.home / "quiet-otter.md")}, runbook=runbook)
    cli.ok("approve", runbook=runbook)

    status = cli.ok("status", runbook=runbook)
    assert (status["stage"], status["run"]["state"]) == ("approved", "not_started")
    assert {u["name"]: u["landed"] for u in status["units"]}["palette"] is True
    unit = cli.ok("unit read", {"unit": "legend"}, runbook=runbook)["unit"]
    assert unit["changes"] == change["changes"]
    assert (
        cli.ok("unit read", {"unit": "palette"}, runbook=runbook)["landing"]["landed_sha"]
        == palette
    )


def test_landing_names_the_unit_commits_git_holds_and_refuses_one_off_the_trunk(cli: Cli) -> None:
    runbook = cli.approved(SESSION)
    base = cli.git(cli.repo, "rev-parse", "HEAD")
    cli.ok("run start", runbook=runbook)

    cli.git(cli.repo, "switch", "--quiet", "--create", "palette-work")
    cli.commit("Add the sixteen-colour table")
    tip = cli.commit("Colour the meter from the table")
    land = {"unit": "palette", "base": base, "landed": tip}
    code, response = cli.refused("unit land", land, runbook=runbook)
    assert (code, response) == (1, {"reason": "not_on_trunk", "sha": tip})

    cli.git(cli.repo, "switch", "--quiet", "trunk")
    cli.git(cli.repo, "merge", "--quiet", "--ff-only", "palette-work")
    cli.ok("unit land", land, runbook=runbook)

    landing = cli.ok("unit read", {"unit": "palette"}, runbook=runbook)["landing"]
    assert (landing["base_sha"], landing["landed_sha"]) == (base, tip)
    assert landing["subject"] == "Colour the meter from the table"
    unit_commits = cli.git(cli.repo, "log", "--format=%s", landing["range"]).splitlines()
    assert unit_commits == ["Colour the meter from the table", "Add the sixteen-colour table"]
