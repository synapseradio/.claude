"""`open` and `status`: `command-line.md` sections 3.1 and 3.4."""

from pathlib import Path

import pytest


def test_open_creates_a_run_book_where_its_home_template_resolves(cli) -> None:
    repo = cli.repository("term-app")
    response = cli.ok(
        "open",
        {
            "name": "usage-meter",
            "directory": str(repo),
            "home_template": "~/plans/{project}/{plan}.runbook",
        },
    )
    runbook = cli.home / "plans/term-app/usage-meter.runbook"
    assert response == {"ok": True, "runbook": str(runbook), "created": True}
    status = cli.ok("status", runbook=runbook)
    assert (status["stage"], status["pass"], status["wait"], status["run"]) == (
        "planning",
        "align",
        {"on": "nothing"},
        {"state": "not_approved"},
    )


def test_open_without_a_template_uses_the_plugin_data_directory(cli) -> None:
    repo = cli.repository("term-app")
    response = cli.ok(
        "open",
        {
            "name": "usage-meter",
            "directory": str(repo),
            "home_template": "${user_config.runbook_home}",
            "plugin_data": str(cli.data),
        },
    )
    assert response["runbook"] == str(cli.data / "runbooks/term-app/usage-meter.runbook")


def test_open_on_an_existing_run_book_returns_it_and_changes_nothing(cli, runbook: Path) -> None:
    cli.ok(
        "record add", {"kind": "intent", "text": "Colours follow the terminal."}, runbook=runbook
    )
    before = (runbook / "state.json").read_bytes()
    response = cli.ok(
        "open",
        {
            "name": "usage-meter",
            "directory": cli.state(runbook)["directory"],
            "home_template": "{data}/runbooks/{plan}.runbook",
            "plugin_data": str(cli.data),
        },
    )
    assert response == {"ok": True, "runbook": str(runbook), "created": False}
    assert (runbook / "state.json").read_bytes() == before


def test_open_records_the_directorys_repository(cli, runbook: Path) -> None:
    repository = cli.state(runbook)["repositories"][0]
    repo = cli.root / "repo"
    assert (repository["root"], repository["trunk"]) == (str(repo.resolve()), "trunk")
    assert repository["base_sha"] == cli.git(repo, "rev-parse", "HEAD")


@pytest.mark.parametrize(
    ("changes", "reason", "field"),
    [
        ({"name": "Usage Meter"}, "field_invalid", "name"),
        ({"directory": "/nowhere/at/all"}, "field_invalid", "directory"),
        ({"home_template": "{data}/{colour}/{plan}"}, "field_invalid", "home_template"),
        ({"home_template": "plans/{plan}"}, "field_invalid", "home_template"),
        ({"home_template": "{data}/{plan}", "plugin_data": None}, "field_missing", "plugin_data"),
        ({"plugin_data": "${CLAUDE_PLUGIN_DATA}"}, "field_invalid", "plugin_data"),
    ],
)
def test_open_refuses_a_template_it_cannot_resolve(
    cli, changes: dict, reason: str, field: str
) -> None:
    data = {
        "name": "usage-meter",
        "directory": str(cli.root),
        "home_template": "{data}/runbooks/{plan}.runbook",
        "plugin_data": str(cli.data),
        **changes,
    }
    data = {key: value for key, value in data.items() if value is not None}
    result = cli("open", data)
    assert (result.code, result.response) == (2, {"ok": False, "reason": reason, "field": field})
    assert list(cli.data.iterdir()) == []


def test_open_refuses_a_repo_token_outside_a_repository(cli) -> None:
    plain = cli.root / "plain"
    plain.mkdir()
    result = cli(
        "open", {"name": "usage-meter", "directory": str(plain), "home_template": "{repo}/{plan}"}
    )
    assert (result.code, result.response) == (
        2,
        {"ok": False, "reason": "field_invalid", "field": "home_template"},
    )


def test_status_lists_units_workers_questions_and_free_files(cli, runbook: Path) -> None:
    unit = {"kind": "unit", "changes": "c", "owns": ["src/meter/render.tsx"]}
    cli.ok("record add", {**unit, "name": "meter-colours"}, runbook=runbook)
    cli.ok("record add", {**unit, "name": "palette", "parent": "meter-colours"}, runbook=runbook)
    cli.ok(
        "worker set",
        {
            "name": "palette-worker",
            "role": "worker",
            "agent_type": "general-purpose",
            "model": "sonnet",
            "effort": "medium",
            "work": "Moves the colour table.",
            "units": ["palette"],
        },
        runbook=runbook,
    )
    cli.ok(
        "worker set",
        {
            "name": "contrast-reader",
            "role": "researcher",
            "agent_type": "general-purpose",
            "model": "sonnet",
            "effort": "low",
            "work": "Finds the contrast.",
            "wave": 1,
        },
        runbook=runbook,
    )
    cli.ok("context put", {"unit": "palette", "name": "table.tsv"}, runbook=runbook, body="8\n")
    cli.ok("document put", {"name": "alignment.md"}, runbook=runbook, body="Aligned.\n")
    cli.ok(
        "record add",
        {"kind": "must-verify", "text": "Bright black exists.", "check": "read it"},
        runbook=runbook,
    )
    status = cli.ok("status", runbook=runbook)
    assert (status["worked_by"], status["form"], status["plan"]) == (
        "coordinator",
        "brief",
        str(runbook / "plan.md"),
    )
    assert status["units"] == [
        {
            "name": "meter-colours",
            "parent": None,
            "units": ["palette"],
            "worker": None,
            "file": str(runbook / "units/meter-colours/unit.md"),
            "context": [],
            "logs": [],
            "landed": False,
        },
        {
            "name": "palette",
            "parent": "meter-colours",
            "units": [],
            "worker": "palette-worker",
            "file": str(runbook / "units/meter-colours/units/palette/unit.md"),
            "context": ["table.tsv"],
            "logs": [],
            "landed": False,
        },
    ]
    assert [w["name"] for w in status["workers"]] == ["palette-worker", "contrast-reader"]
    assert status["workers"][1]["units"] == []
    assert status["questions"] == [
        {
            "worker": "contrast-reader",
            "file": str(runbook / "questions/contrast-reader/question.md"),
            "answer": None,
        }
    ]
    assert status["documents"] == [
        {"name": "alignment.md", "file": str(runbook / "plan-documents/alignment.md")}
    ]
    assert status["open"] == {"must_verify": ["must-verify-1"], "must_determine": []}
    assert (status["handoffs"], status["logs"], status["published"]) == ([], [], None)


@pytest.mark.parametrize(
    ("units", "worked_by", "form"),
    [(0, "undecided", "brief"), (1, "session", "lean"), (2, "coordinator", "brief")],
)
def test_status_derives_who_works_the_plan_from_the_unit_records(
    cli, runbook: Path, units: int, worked_by: str, form: str
) -> None:
    for number in range(units):
        cli.ok(
            "record add",
            {
                "kind": "unit",
                "name": f"unit-{number}",
                "changes": "c",
                "owns": [f"src/{number}.ts"],
            },
            runbook=runbook,
        )
    status = cli.ok("status", runbook=runbook)
    assert (status["worked_by"], status["form"]) == (worked_by, form)


def test_status_outside_planning_shows_no_pass_and_no_wait(cli, runbook: Path) -> None:
    planning = cli.state(runbook)["planning"]
    cli.set_state(runbook, planning={**planning, "stage": "approved"})
    status = cli.ok("status", runbook=runbook)
    assert (status["stage"], status["pass"], status["wait"]) == ("approved", None, None)


def test_status_says_whether_the_published_plan_is_still_current(cli, runbook: Path) -> None:
    import hashlib

    plan_bytes = (runbook / "plan.md").read_bytes()
    mode_file = cli.root / "quiet-otter.md"
    mode_file.write_bytes(plan_bytes)
    planning = cli.state(runbook)["planning"]
    published = {
        "plan_mode_file": str(mode_file),
        "sha256": hashlib.sha256(plan_bytes).hexdigest(),
        "held_sha256": None,
    }
    cli.set_state(runbook, planning={**planning, "stage": "published", "published": published})
    assert cli.ok("status", runbook=runbook)["published"] == {
        "plan_mode_file": str(mode_file),
        "current": True,
    }
    mode_file.write_text("changed\n")
    assert cli.ok("status", runbook=runbook)["published"]["current"] is False
