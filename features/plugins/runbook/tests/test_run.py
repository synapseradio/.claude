"""Tests for the handover, run, log, and land commands.

Expected values come from the design of the CLI and its state file: section 1.3
for the run's transitions, 2.3 for the command set, and 6.1 for tests 10 to 12.
Run with `make test ARGS=features/plugins/runbook/tests/test_run.py`.
"""

import subprocess
from pathlib import Path

import pytest
from conftest import first_line, set_state, state_of

NOT_STARTED = {"state": "not_started", "by": "coordinator"}
FINISHING = {"state": "finishing", "by": "coordinator"}


def unit(name: str, owns: list[str]) -> dict:
    return {"kind": "unit", "id": name, "changes": "c", "owns": owns,
            "provides": [], "consumes": [], "waits": []}  # fmt: skip


def approve(runbook: Path, run: dict = NOT_STARTED, **changes: object) -> None:
    set_state(
        runbook,
        planning={"stage": "approved", "sha256": "0" * 64, "at": "2026-01-01T00:00:00+00:00"},
        run=run,
        **changes,
    )


def start(cli, runbook: Path) -> subprocess.CompletedProcess[str]:
    return cli("run", "start", "--runbook", str(runbook))


def log(cli, runbook: Path, kind: str, *flags: str) -> subprocess.CompletedProcess[str]:
    return cli("log", "--runbook", str(runbook), "--kind", kind, *flags)


def spawn(
    cli, runbook: Path, worker: str, agent_id: str = "a1"
) -> subprocess.CompletedProcess[str]:
    return log(
        cli, runbook, "spawn",
        "--worker", worker, "--agent-type", "general-purpose", "--agent-id", agent_id,
        "--model", "sonnet", "--effort", "medium",
    )  # fmt: skip


def land(
    cli, runbook: Path, worker: str, base: str, landed: str, *flags: str
) -> subprocess.CompletedProcess[str]:
    return cli(
        "land", "--runbook", str(runbook), "--worker", worker, "--base", base, "--landed", landed,
        *flags,
    )  # fmt: skip


@pytest.fixture
def running(cli, runbook_dir: Path) -> Path:
    """An approved run book with two workers whose units own `a.py#f` and `a.py`."""
    approve(
        runbook_dir,
        readiness=[unit("one", ["a.py#f"]), unit("two", ["a.py"]), unit("three", ["b.py"])],
        files=[
            {"name": "lane-one.md", "kind": "lane", "reader": "w-one", "units": ["one"]},
            {"name": "lane-two.md", "kind": "lane", "reader": "w-two", "units": ["two"]},
            {"name": "lane-three.md", "kind": "lane", "reader": "w-three", "units": ["three"]},
        ],
    )
    assert start(cli, runbook_dir).returncode == 0
    return runbook_dir


def test_handover_prints_design_text_and_every_path_and_no_worker_or_output_text(
    cli, runbook_dir: Path
) -> None:
    (runbook_dir / "plan.md").write_text("PLAN-BODY\n")
    (runbook_dir / "lane-w.md").write_text("WORKER-BODY\n")
    (runbook_dir / "artifacts/note.md").write_text("DESIGN-BODY\n")
    (runbook_dir / "artifacts/result.md").write_text("OUTPUT-BODY\n")
    approve(
        runbook_dir,
        artifacts=[
            {"path": "artifacts/readiness.md", "kind": "design", "writer": "runbook"},
            {"path": "artifacts/note.md", "kind": "design", "writer": "w"},
            {"path": "artifacts/result.md", "kind": "output", "writer": "w"},
        ],
    )
    assert cli("init", "--parent", str(runbook_dir), "--plan-name", "child").returncode == 0

    result = cli("handover", "--runbook", str(runbook_dir))

    assert result.returncode == 0, result.stderr
    paths = first_line(result)["paths"]
    assert paths["worker_files"] == [str(runbook_dir / "lane-w.md")]
    assert paths["design_artifacts"] == [
        str(runbook_dir / "artifacts/readiness.md"),
        str(runbook_dir / "artifacts/note.md"),
    ]
    assert paths["other_artifacts"] == [str(runbook_dir / "artifacts/result.md")]
    assert [entry["runbook"] for entry in paths["subplans"]] == [
        str(runbook_dir / "subplans/child.runbook")
    ]
    assert "DESIGN-BODY" in result.stdout
    assert "WORKER-BODY" not in result.stdout
    assert "OUTPUT-BODY" not in result.stdout


def test_handover_before_approval_exits_1(cli, runbook_dir: Path) -> None:
    result = cli("handover", "--runbook", str(runbook_dir))

    assert result.returncode == 1


def test_run_start_opens_wave_1_and_logs_run_start_once(cli, runbook_dir: Path) -> None:
    approve(runbook_dir)

    first = start(cli, runbook_dir)
    second = start(cli, runbook_dir)

    assert first.returncode == 0, first.stderr
    assert state_of(runbook_dir)["run"] == {
        "state": "running", "by": "coordinator", "wave": 1, "workers": []
    }  # fmt: skip
    assert [event["kind"] for event in state_of(runbook_dir)["events"]] == ["run-start"]
    assert "run-start" in (runbook_dir / "logs/coordinator-log.md").read_text()
    assert second.returncode == 1
    assert first_line(second)["run"]["state"] == "running"


def test_run_start_before_approval_exits_1(cli, runbook_dir: Path) -> None:
    assert start(cli, runbook_dir).returncode == 1
    assert state_of(runbook_dir)["run"] == {"state": "not_approved"}


def test_a_subplans_run_starts_once_the_plan_above_it_is_approved(cli, runbook_dir: Path) -> None:
    made = cli("init", "--parent", str(runbook_dir), "--plan-name", "kid")
    kid = Path(first_line(made)["runbook"])
    handed_back = {"stage": "handed_back", "to": str(runbook_dir), "at": "t"}
    set_state(kid, planning=handed_back, readiness=[unit("x", ["x.py"]), unit("y", ["y.py"])])

    early = start(cli, kid)
    approve(runbook_dir)
    started = start(cli, kid)

    assert early.returncode == 1
    assert started.returncode == 0, started.stderr
    assert first_line(started)["run"]["by"] == "coordinator"


def test_run_finish_is_refused_before_the_last_wave_ends(cli, running: Path) -> None:
    set_state(running, readiness=[])

    assert cli("run", "finish", "--runbook", str(running)).returncode == 1
    assert state_of(running)["run"]["state"] == "running"


def test_run_finish_waits_for_a_check_of_every_done_when(cli, running: Path) -> None:
    set_state(
        running,
        readiness=[
            {"kind": "story", "id": "story-1", "text": "t", "done_when": "d"},
            {"kind": "story", "id": "story-2", "text": "t", "done_when": "d"},
        ],
        run=FINISHING,
    )
    check = ("--command", "make test", "--result", "passed", "--detail", "ok")

    assert log(cli, running, "check", *check, "--story", "story-1").returncode == 0
    refused = cli("run", "finish", "--runbook", str(running))
    assert log(cli, running, "check", *check, "--story", "story-2").returncode == 0
    finished = cli("run", "finish", "--runbook", str(running))

    assert refused.returncode == 1
    assert first_line(refused)["unchecked_done_when"] == ["story-2"]
    assert finished.returncode == 0, finished.stderr
    assert state_of(running)["run"]["state"] == "done"


def test_run_finish_does_not_count_a_failed_check(cli, running: Path) -> None:
    story = {"kind": "story", "id": "s", "text": "t", "done_when": "d"}
    set_state(running, readiness=[story], run=FINISHING)
    failed = ("--command", "make test", "--result", "failed", "--detail", "x", "--story", "s")
    assert log(cli, running, "check", *failed).returncode == 0

    result = cli("run", "finish", "--runbook", str(running))

    assert result.returncode == 1
    assert first_line(result)["unchecked_done_when"] == ["s"]


def test_run_stop_records_the_reason_and_a_done_run_cannot_stop(cli, running: Path) -> None:
    stopped = cli("run", "stop", "--runbook", str(running), "--reason", "plan withdrawn")

    assert stopped.returncode == 0, stopped.stderr
    assert state_of(running)["run"]["state"] == "stopped"
    assert state_of(running)["run"]["reason"] == "plan withdrawn"
    set_state(running, run={"state": "done", "by": "coordinator", "at": "t"})
    assert cli("run", "stop", "--runbook", str(running), "--reason", "r").returncode == 1


def test_spawn_overlapping_a_running_workers_paths_exits_1_and_writes_nothing(
    cli, running: Path
) -> None:
    assert spawn(cli, running, "w-one").returncode == 0
    before = state_of(running)

    result = spawn(cli, running, "w-two", "a2")

    assert result.returncode == 1
    report = first_line(result)
    assert report["other_worker"] == "w-one"
    assert report["path"] == "a.py"
    assert state_of(running) == before
    assert spawn(cli, running, "w-three", "a3").returncode == 0


def test_a_spawn_records_the_worker_and_a_blocked_report_allows_one_replacement(
    cli, running: Path
) -> None:
    assert spawn(cli, running, "w-one").returncode == 0
    assert spawn(cli, running, "w-one", "dup").returncode == 1
    blocked = log(cli, running, "report", "--worker", "w-one", "--first-line", "blocked: why?")
    assert blocked.returncode == 0, blocked.stderr
    worker = state_of(running)["run"]["workers"][0]
    assert worker["status"] == "blocked"
    assert worker["question"] == "why?"

    replaced = spawn(cli, running, "w-one", "a9")

    assert replaced.returncode == 0, replaced.stderr
    workers = state_of(running)["run"]["workers"]
    assert [(w["roster"], w["agent_id"], w["attempt"], w["status"]) for w in workers] == [
        ("w-one", "a9", 2, "running")
    ]
    failed = log(cli, running, "report", "--worker", "w-one", "--first-line", "no report")
    assert failed.returncode == 0, failed.stderr
    assert spawn(cli, running, "w-one", "a10").returncode == 1


def test_a_blocked_worker_reports_again_once_it_is_answered(cli, running: Path) -> None:
    assert spawn(cli, running, "w-one").returncode == 0
    report = ("report", "--worker", "w-one", "--first-line")
    assert log(cli, running, *report, "blocked: why?").returncode == 0

    resumed = log(cli, running, *report, "landed 4c1e9aa feat: x")

    assert resumed.returncode == 0, resumed.stderr
    assert state_of(running)["run"]["workers"][0]["status"] == "running"


def test_a_researcher_answers_with_no_landing_and_holds_the_wave_until_then(
    cli, running: Path
) -> None:
    researcher = {"name": "agent-q.md", "kind": "researcher", "reader": "q", "units": []}
    set_state(running, files=[researcher], readiness=[], waves={"waves": [[]]})
    assert spawn(cli, running, "q").returncode == 0

    early = log(cli, running, "wave-end", "--wave", "1")
    answered = log(cli, running, "report", "--worker", "q", "--first-line", "It is in a.py")
    ended = log(cli, running, "wave-end", "--wave", "1")

    assert first_line(early)["not_landed"] == ["q"]
    assert answered.returncode == 0, answered.stderr
    assert ended.returncode == 0, ended.stderr


def test_a_report_that_is_neither_landed_nor_blocked_fails_the_worker(cli, running: Path) -> None:
    assert spawn(cli, running, "w-one").returncode == 0

    result = log(cli, running, "report", "--worker", "w-one", "--first-line", "no report")

    assert result.returncode == 0, result.stderr
    worker = state_of(running)["run"]["workers"][0]
    assert (worker["status"], worker["reason"]) == ("failed", "no report")


def test_a_wave_waits_on_the_agent_the_roster_gives_its_subplan(cli, runbook_dir: Path) -> None:
    repo = cli.root / "repo"
    base = cli.git(repo, "rev-parse", "HEAD")
    assert cli("init", "--parent", str(runbook_dir), "--plan-name", "kid").returncode == 0
    (runbook_dir / "plan.md").write_text(
        "# P\n\n## Coordination\n\n### Roster\n\n| agent | owns |\n| --- | --- |\n"
        "| kid-lead | subplan kid |\n"
    )
    approve(runbook_dir, readiness=[unit("kid", ["k.py"])])
    assert start(cli, runbook_dir).returncode == 0

    early = log(cli, runbook_dir, "wave-end", "--wave", "1")
    assert land(cli, runbook_dir, "kid-lead", base, base).returncode == 0
    ended = log(cli, runbook_dir, "wave-end", "--wave", "1")

    assert first_line(early)["not_landed"] == ["kid-lead"]
    assert ended.returncode == 0, ended.stderr


def test_each_wave_ends_once_its_own_workers_have_landed_and_the_last_starts_finishing(
    cli, runbook_dir: Path
) -> None:
    repo = cli.root / "repo"
    base = cli.git(repo, "rev-parse", "HEAD")
    cli.git(repo, "commit", "--allow-empty", "-m", "feat: x")
    landed = cli.git(repo, "rev-parse", "HEAD")
    after_one = {**unit("three", ["b.py"]), "waits": [{"unit": "one", "needs": "code"}]}
    approve(
        runbook_dir,
        readiness=[unit("one", ["a.py"]), after_one],
        files=[
            {"name": "lane-one.md", "kind": "lane", "reader": "w-one", "units": ["one"]},
            {"name": "lane-three.md", "kind": "lane", "reader": "w-three", "units": ["three"]},
        ],
    )
    running = runbook_dir
    assert first_line(start(cli, running))["waves"]["waves"] == [["one"], ["three"]]

    unspawned = log(cli, running, "wave-end", "--wave", "1")
    assert spawn(cli, running, "w-one").returncode == 0
    assert spawn(cli, running, "w-three", "a3").returncode == 0
    early = log(cli, running, "wave-end", "--wave", "1")
    assert land(cli, running, "w-one", base, landed).returncode == 0
    ended = log(cli, running, "wave-end", "--wave", "1")
    wrong_wave = log(cli, running, "wave-start", "--wave", "3")
    started = log(cli, running, "wave-start", "--wave", "2")

    assert first_line(unspawned)["not_landed"] == ["w-one"]
    assert first_line(early)["not_landed"] == ["w-one"]
    assert ended.returncode == 0, ended.stderr
    assert state_of(running)["run"]["wave"] == 2
    assert wrong_wave.returncode == 1
    assert started.returncode == 0, started.stderr
    assert log(cli, running, "wave-end", "--wave", "2").returncode == 1
    assert land(cli, running, "w-three", base, landed).returncode == 0
    assert log(cli, running, "wave-end", "--wave", "2").returncode == 0
    assert state_of(running)["run"]["state"] == "finishing"


def test_log_appends_each_event_kind_and_regenerates_the_log_view(cli, running: Path) -> None:
    calls = [
        ("question", "--mark", "[^?]", "--text", "which?"),
        ("answer", "--text", "this one"),
        ("note", "--text", "split start"),
        ("check", "--command", "make", "--result", "passed", "--detail", "ok"),
    ]

    for kind, *flags in calls:
        result = log(cli, running, kind, *flags)
        assert result.returncode == 0, result.stderr

    kinds = [event["kind"] for event in state_of(running)["events"]]
    assert kinds == ["run-start", "question", "answer", "note", "check"]
    assert "which?" in (running / "logs/coordinator-log.md").read_text()


def test_log_before_the_run_starts_exits_1(cli, runbook_dir: Path) -> None:
    approve(runbook_dir)

    result = log(cli, runbook_dir, "note", "--text", "early")

    assert result.returncode == 1
    assert state_of(runbook_dir)["events"] == []


def test_land_records_range_subject_and_diff_without_branch_or_rebase(cli, running: Path) -> None:
    repo = cli.root / "repo"
    base = cli.git(repo, "rev-parse", "HEAD")
    cli.git(repo, "commit", "--allow-empty", "-m", "feat(x): add the thing")
    landed = cli.git(repo, "rev-parse", "HEAD")
    assert spawn(cli, running, "w-one").returncode == 0

    result = land(cli, running, "w-one", base, landed)

    assert result.returncode == 0, result.stderr
    record = first_line(result)
    assert record == {
        "worker": "w-one",
        "base_sha": base,
        "landed_sha": landed,
        "range": f"{base}..{landed}",
        "diff": f"git -C {state_of(running)['repo']['primary']} diff {base}..{landed}",
        "subject": "feat(x): add the thing",
    }
    state = state_of(running)
    assert state["landings"] == [record]
    assert state["run"]["workers"][0]["status"] == "landed"
    assert state["events"][-1]["kind"] == "landed"
    assert land(cli, running, "w-one", base, landed).returncode == 1


def test_land_keeps_the_branch_and_rebase_outcome_it_is_given(cli, running: Path) -> None:
    repo = cli.root / "repo"
    base = cli.git(repo, "rev-parse", "HEAD")
    cli.git(repo, "commit", "--allow-empty", "-m", "feat: y")
    landed = cli.git(repo, "rev-parse", "HEAD")

    result = land(
        cli, running, "w-one", base, landed, "--branch", "b1", "--rebase", "resolved:a.py,b.py"
    )

    record = first_line(result)
    assert record["branch"] == "b1"
    assert record["rebase"] == {"resolved": ["a.py", "b.py"]}
    other = land(cli, running, "w-two", base, landed, "--rebase", "clean")
    assert first_line(other)["rebase"] == "clean"
    assert land(cli, running, "w-three", base, landed, "--rebase", "sideways").returncode == 2


def test_land_finds_the_commit_in_each_repository_tools_recorded(cli, running: Path) -> None:
    second = cli.repository("second")
    base = cli.git(second, "rev-parse", "HEAD")
    cli.git(second, "commit", "--allow-empty", "-m", "feat: far")
    landed = cli.git(second, "rev-parse", "HEAD")

    unknown = land(cli, running, "w-one", base, landed)
    recorded = cli("tools", "--repo", str(second), "--runbook", str(running))
    known = land(cli, running, "w-one", base, landed)

    assert unknown.returncode == 1
    assert "runbook tools" in first_line(unknown)["reason"]
    assert recorded.returncode == 0, recorded.stderr
    assert known.returncode == 0, known.stdout
    assert str(second.resolve()) in first_line(known)["diff"]


def test_land_of_a_commit_off_the_trunk_exits_1_and_writes_nothing(cli, running: Path) -> None:
    repo = cli.root / "repo"
    base = cli.git(repo, "rev-parse", "HEAD")
    cli.git(repo, "switch", "--create", "side")
    cli.git(repo, "commit", "--allow-empty", "-m", "off trunk")
    off = cli.git(repo, "rev-parse", "HEAD")
    cli.git(repo, "switch", "trunk")
    cli.git(repo, "commit", "--allow-empty", "-m", "on trunk")
    on = cli.git(repo, "rev-parse", "HEAD")
    before = state_of(running)

    refused = land(cli, running, "w-one", base, off)
    backwards = land(cli, running, "w-one", on, base)

    assert refused.returncode == 1
    assert backwards.returncode == 1
    assert state_of(running) == before
