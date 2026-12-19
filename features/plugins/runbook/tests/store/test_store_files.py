"""The files commands: `command-line.md` sections 3.3, 3.16, 3.17, 3.19, 3.20, and 3.23."""

from pathlib import Path

import pytest

WORKER = {
    "name": "palette-worker",
    "role": "worker",
    "agent_type": "general-purpose",
    "model": "sonnet",
    "effort": "medium",
    "work": "Moves the colour table into a module of its own.",
    "units": ["palette"],
    "summary": "the palette module",
    "checks": {"command": "bun test src/meter/palette.test.ts", "result": "0 fail"},
    "hook_runs": "biome format, biome lint, tsc",
    "commit_rule": "One commit through the hooks, subject in the imperative.",
}
RESEARCHER = {
    "name": "contrast-reader",
    "role": "researcher",
    "agent_type": "general-purpose",
    "model": "sonnet",
    "effort": "low",
    "work": "Finds how bright black reads on the default background.",
    "wave": 1,
    "question": "Does bright black reach 4.5 to 1?",
}


def unit(name: str, **fields: object) -> dict:
    return {
        "kind": "unit",
        "name": name,
        "changes": f"Builds {name}.",
        "owns": [f"src/meter/{name}.ts"],
        **fields,
    }


@pytest.fixture
def units(cli, runbook: Path) -> Path:
    """The units `meter-colours`, `palette` under it, and `legend`, each with a contract."""
    cli.ok(
        "record add",
        {"kind": "contract", "name": "palette-api", "status": "fixed", "boundary": "b"},
        runbook=runbook,
    )
    cli.ok("record add", unit("meter-colours"), runbook=runbook)
    cli.ok(
        "record add",
        unit("palette", parent="meter-colours", provides=["palette-api"]),
        runbook=runbook,
    )
    cli.ok("record add", unit("legend", consumes=["palette-api"]), runbook=runbook)
    return runbook


def refused(cli, runbook: Path, command: str, data: dict, body: str | None = None) -> tuple:
    result = cli(command, data, runbook=runbook, body=body)
    return result.code, result.response


def test_plan_set_stores_each_field_whole_and_plan_read_returns_every_field(
    cli, runbook: Path
) -> None:
    cli.ok(
        "plan set",
        {"goal": "The meter draws in sixteen colours.", "conventions": ["one", "two"]},
        runbook=runbook,
    )
    cli.ok("plan set", {"conventions": ["three"]}, runbook=runbook)
    plan = cli.ok("plan read", runbook=runbook)["plan"]
    assert (plan["goal"], plan["conventions"], plan["title"]) == (
        "The meter draws in sixteen colours.",
        ["three"],
        None,
    )
    assert "sessions" in plan and "tooling" in plan


def test_plan_set_refuses_an_empty_object_and_a_malformed_field(cli, runbook: Path) -> None:
    assert refused(cli, runbook, "plan set", {}) == (
        2,
        {"ok": False, "reason": "field_missing", "field": "title"},
    )
    bad_date = {"tooling": [{"command": "bun test", "result": "pass", "date": "today"}]}
    assert refused(cli, runbook, "plan set", bad_date) == (
        2,
        {"ok": False, "reason": "field_invalid", "field": "tooling.0.date"},
    )


def test_worker_set_stores_a_worker_and_replaces_it_by_name(cli, units: Path) -> None:
    assert cli.ok("worker set", WORKER, runbook=units) == {
        "ok": True,
        "created": True,
        "file": None,
    }
    replaced = {**WORKER, "units": ["meter-colours"]}
    assert cli.ok("worker set", replaced, runbook=units)["created"] is False
    assert cli.state(units)["workers"] == [replaced]


def test_worker_set_gives_a_researcher_its_question_file(cli, units: Path) -> None:
    response = cli.ok("worker set", RESEARCHER, runbook=units)
    question = units / "questions/contrast-reader/question.md"
    assert response == {"ok": True, "created": True, "file": str(question)}
    assert question.is_file()


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({**WORKER, "units": ["swatch"]}, (1, {"reason": "record_missing", "id": "swatch"})),
        ({**WORKER, "wave": 1}, (2, {"reason": "field_unknown", "field": "wave"})),
        ({**RESEARCHER, "units": ["palette"]}, (2, {"reason": "field_unknown", "field": "units"})),
        ({**WORKER, "role": "coordinator"}, (2, {"reason": "field_invalid", "field": "role"})),
    ],
)
def test_worker_set_refuses_a_worker_its_role_does_not_allow(
    cli, units: Path, data: dict, expected: tuple
) -> None:
    assert refused(cli, units, "worker set", data) == (expected[0], {"ok": False, **expected[1]})


def test_a_researcher_with_an_answer_keeps_its_role_and_its_place(cli, units: Path) -> None:
    cli.ok("worker set", RESEARCHER, runbook=units)
    cli.ok(
        "answer put", {"worker": "contrast-reader"}, runbook=units, body="It reads at 4.6 to 1.\n"
    )
    as_worker = {**WORKER, "name": "contrast-reader"}
    expected = (1, {"ok": False, "reason": "worker_has_files", "worker": "contrast-reader"})
    assert refused(cli, units, "worker set", as_worker) == expected
    assert refused(cli, units, "worker drop", {"name": "contrast-reader"}) == expected


def test_worker_drop_removes_the_worker_and_a_researchers_directory(cli, units: Path) -> None:
    cli.ok("worker set", WORKER, runbook=units)
    cli.ok("worker set", RESEARCHER, runbook=units)
    cli.ok("unit note", {"unit": "palette", "note": "Bright black stays."}, runbook=units)
    cli.ok("worker drop", {"name": "palette-worker"}, runbook=units)
    cli.ok("worker drop", {"name": "contrast-reader"}, runbook=units)
    assert cli.state(units)["workers"] == []
    assert not (units / "questions").exists()
    assert (units / "units/meter-colours/units/palette/notes.md").is_file()
    assert refused(cli, units, "worker drop", {"name": "palette-worker"}) == (
        1,
        {"ok": False, "reason": "worker_missing", "worker": "palette-worker"},
    )


def test_worker_read_returns_the_worker_the_leaves_it_holds_and_the_plan_parts(
    cli, units: Path
) -> None:
    cli.ok("record add", unit("swatch", parent="meter-colours"), runbook=units)
    cli.ok(
        "record set",
        {"id": "palette", "waits": [{"unit": "swatch", "needs": "the swatch"}]},
        runbook=units,
    )
    cli.ok("plan set", {"constraints": "Every commit goes through the hooks."}, runbook=units)
    holder = {**WORKER, "units": ["meter-colours"]}
    cli.ok("worker set", holder, runbook=units)
    assert cli.ok("worker read", {"name": "palette-worker"}, runbook=units)["holds"] == [
        "palette",
        "swatch",
    ]
    cli.ok("waves", runbook=units)
    response = cli.ok("worker read", {"name": "palette-worker"}, runbook=units)
    assert response == {
        "ok": True,
        "worker": holder,
        "holds": ["swatch", "palette"],
        "plan": {
            "glossary": [],
            "constraints": "Every commit goes through the hooks.",
            "conventions": [],
        },
        "file": None,
        "answer": None,
        "runbook": str(units),
    }
    assert refused(cli, units, "worker read", {"name": "legend-worker"}) == (
        1,
        {"ok": False, "reason": "worker_missing", "worker": "legend-worker"},
    )


def test_unit_read_returns_the_unit_with_its_worker_contracts_and_files(cli, units: Path) -> None:
    cli.ok("worker set", WORKER, runbook=units)
    cli.ok("unit note", {"unit": "palette", "note": "Bright black stays."}, runbook=units)
    cli.ok("context put", {"unit": "palette", "name": "table.tsv"}, runbook=units, body="8\n")
    response = cli.ok("unit read", {"unit": "palette"}, runbook=units)
    assert response["unit"]["id"] == "palette"
    assert (response["ancestors"], response["units"]) == (["meter-colours"], [])
    assert response["worker"] == WORKER
    assert [c["id"] for c in response["contracts"]] == ["palette-api"]
    assert [n["note"] for n in response["notes"]] == ["Bright black stays."]
    assert (response["context"], response["logs"], response["landing"]) == (["table.tsv"], [], None)
    assert response["file"] == str(units / "units/meter-colours/units/palette/unit.md")
    parent = cli.ok("unit read", {"unit": "meter-colours"}, runbook=units)
    assert (parent["units"], parent["worker"]) == (["palette"], None)
    assert refused(cli, units, "unit read", {"unit": "swatch"}) == (
        1,
        {"ok": False, "reason": "record_missing", "id": "swatch"},
    )


def test_a_note_outlives_the_worker_that_held_its_unit(cli, units: Path) -> None:
    cli.ok("worker set", WORKER, runbook=units)
    cli.ok("unit note", {"unit": "palette", "note": "Bright black stays."}, runbook=units)
    cli.ok("worker drop", {"name": "palette-worker"}, runbook=units)
    cli.ok("worker set", {**WORKER, "name": "palette-worker-2"}, runbook=units)
    response = cli.ok("unit read", {"unit": "palette"}, runbook=units)
    assert [n["note"] for n in response["notes"]] == ["Bright black stays."]
    assert response["worker"]["name"] == "palette-worker-2"


def test_unit_note_refuses_a_unit_no_record_names(cli, units: Path) -> None:
    assert refused(cli, units, "unit note", {"unit": "swatch", "note": "n"}) == (
        1,
        {"ok": False, "reason": "record_missing", "id": "swatch"},
    )


def test_document_put_stores_the_bytes_below_the_object_and_document_read_prints_them(
    cli, runbook: Path
) -> None:
    body = "The meter keeps its fallback;\n\ntruecolor is added beside it.\n"
    response = cli.ok("document put", {"name": "alignment.md"}, runbook=runbook, body=body)
    path = runbook / "plan-documents/alignment.md"
    assert response == {"ok": True, "file": str(path), "created": True}
    assert path.read_text() == body
    again = cli.ok("document put", {"name": "alignment.md"}, runbook=runbook, body="Replaced.\n")
    assert again["created"] is False
    result = cli("document read", {"name": "alignment.md"}, runbook=runbook)
    assert (result.code, result.response, result.text) == (0, {"ok": True}, b"Replaced.\n")


@pytest.mark.parametrize(
    "stdin",
    [
        b'{"name": "alignment.md"}',
        b'{"name": "alignment.md"}\ntext',
        b'{"name": "alignment.md"}\n\n',
    ],
)
def test_document_put_refuses_input_without_a_body(cli, runbook: Path, stdin: bytes) -> None:
    result = cli("document put", runbook=runbook, stdin=stdin)
    assert (result.code, result.response) == (2, {"ok": False, "reason": "body_missing"})


def test_documents_and_logs_keep_the_rendered_names_for_themselves(cli, runbook: Path) -> None:
    source = cli.root / "run.log"
    source.write_text("ok\n")
    assert refused(cli, runbook, "document put", {"name": "readiness.md"}, "text") == (
        2,
        {"ok": False, "reason": "field_invalid", "field": "name"},
    )
    assert refused(
        cli, runbook, "log put", {"name": "coordinator-log.md", "source": str(source)}
    ) == (
        2,
        {"ok": False, "reason": "field_invalid", "field": "name"},
    )
    for name in ("readiness.md", "design.md"):
        assert refused(cli, runbook, "document read", {"name": name}) == (
            1,
            {"ok": False, "reason": "document_missing", "name": name},
        )


def test_context_put_writes_into_the_units_own_directory_at_any_depth(cli, units: Path) -> None:
    body = b"index\tname\n8\tbright-black\n"
    response = cli.ok(
        "context put", {"unit": "palette", "name": "table.tsv"}, runbook=units, body=body
    )
    path = units / "units/meter-colours/units/palette/context/table.tsv"
    assert response == {"ok": True, "file": str(path), "created": True}
    result = cli("context read", {"unit": "palette", "name": "table.tsv"}, runbook=units)
    assert result.text == body
    assert refused(cli, units, "context put", {"unit": "swatch", "name": "t"}, "x") == (
        1,
        {"ok": False, "reason": "record_missing", "id": "swatch"},
    )
    assert refused(cli, units, "context read", {"unit": "legend", "name": "table.tsv"}) == (
        1,
        {"ok": False, "reason": "context_missing", "unit": "legend", "name": "table.tsv"},
    )


def test_answer_put_writes_the_researchers_answer_file(cli, units: Path) -> None:
    cli.ok("worker set", RESEARCHER, runbook=units)
    assert refused(cli, units, "answer read", {"worker": "contrast-reader"}) == (
        1,
        {"ok": False, "reason": "answer_missing", "worker": "contrast-reader"},
    )
    response = cli.ok(
        "answer put", {"worker": "contrast-reader"}, runbook=units, body="4.6 to 1.\n"
    )
    path = units / "questions/contrast-reader/answer.md"
    assert response == {"ok": True, "file": str(path), "created": True}
    assert cli("answer read", {"worker": "contrast-reader"}, runbook=units).text == b"4.6 to 1.\n"
    assert cli.ok("status", runbook=units)["questions"][0]["answer"] == str(path)


def test_answer_put_refuses_a_worker_that_is_no_researcher(cli, units: Path) -> None:
    cli.ok("worker set", WORKER, runbook=units)
    for name in ("palette-worker", "nobody"):
        expected = (1, {"ok": False, "reason": "worker_missing", "worker": name})
        assert refused(cli, units, "answer put", {"worker": name}, "x") == expected
        assert refused(cli, units, "answer read", {"worker": name}) == expected


def test_log_put_copies_a_file_into_a_units_logs_or_the_top_level_logs(cli, units: Path) -> None:
    source = cli.root / "palette-tests.log"
    source.write_bytes(b"12 pass, 0 fail\n")
    response = cli.ok(
        "log put",
        {"unit": "palette", "name": "palette-tests.log", "source": str(source)},
        runbook=units,
    )
    in_unit = units / "units/meter-colours/units/palette/logs/palette-tests.log"
    assert response == {"ok": True, "file": str(in_unit), "created": True}
    top = cli.ok("log put", {"name": "suite.log", "source": str(source)}, runbook=units)
    assert top["file"] == str(units / "logs/suite.log")
    assert in_unit.read_bytes() == source.read_bytes() == (units / "logs/suite.log").read_bytes()
    assert cli.ok("status", runbook=units)["logs"] == ["suite.log"]


def test_log_put_refuses_a_source_it_cannot_take(cli, units: Path) -> None:
    inside = units / "plan.md"
    missing = cli.root / "missing.log"
    assert refused(cli, units, "log put", {"name": "a.log", "source": "relative.log"}) == (
        2,
        {"ok": False, "reason": "field_invalid", "field": "source"},
    )
    assert refused(cli, units, "log put", {"name": "a.log", "source": str(inside)}) == (
        2,
        {"ok": False, "reason": "field_invalid", "field": "source"},
    )
    assert refused(cli, units, "log put", {"name": "a.log", "source": str(missing)}) == (
        3,
        {"ok": False, "reason": "path_unreadable", "path": str(missing)},
    )
    source = cli.root / "a.log"
    source.write_text("x\n")
    assert refused(
        cli, units, "log put", {"unit": "swatch", "name": "a.log", "source": str(source)}
    ) == (
        1,
        {"ok": False, "reason": "record_missing", "id": "swatch"},
    )


HANDOFF = {
    "session": "first-half",
    "starts_at": "the legend unit",
    "landed": [{"sha": "9d3e7aa", "subject": "move the palette", "base": "4be1c02"}],
    "state": "none",
    "waiting_on": "none",
    "learned": ["Row 8 is bright black, src/meter/table.ts:8"],
    "changed": [],
    "open": [],
    "first_step": "runbook status, which reads stage approved",
}


def test_handoff_write_stores_the_note_and_handoff_read_returns_it(cli, units: Path) -> None:
    cli.ok(
        "plan set",
        {"sessions": [{"name": "first-half", "units": ["meter-colours"]}]},
        runbook=units,
    )
    assert refused(cli, units, "handoff read", {"session": "first-half"}) == (
        1,
        {"ok": False, "reason": "handoff_missing", "session": "first-half"},
    )
    response = cli.ok("handoff write", HANDOFF, runbook=units)
    assert response == {"ok": True, "file": str(units / "handoffs/first-half.md")}
    assert cli.ok("handoff read", {"session": "first-half"}, runbook=units)["handoff"] == HANDOFF
    other = {**HANDOFF, "session": "second-half"}
    for command, data in (("handoff write", other), ("handoff read", {"session": "second-half"})):
        assert refused(cli, units, command, data) == (
            1,
            {"ok": False, "reason": "session_missing", "session": "second-half"},
        )


def test_the_approved_stage_accepts_notes_context_answers_logs_and_handoffs(
    cli, units: Path
) -> None:
    cli.ok("worker set", RESEARCHER, runbook=units)
    cli.ok(
        "plan set",
        {"sessions": [{"name": "first-half", "units": ["meter-colours"]}]},
        runbook=units,
    )
    source = cli.root / "run.log"
    source.write_text("ok\n")
    planning = cli.state(units)["planning"]
    cli.set_state(units, planning={**planning, "stage": "approved"})
    cli.ok("unit note", {"unit": "palette", "note": "n"}, runbook=units)
    cli.ok("context put", {"unit": "palette", "name": "t.tsv"}, runbook=units, body="x")
    cli.ok("answer put", {"worker": "contrast-reader"}, runbook=units, body="x")
    cli.ok("log put", {"name": "run.log", "source": str(source)}, runbook=units)
    cli.ok("handoff write", HANDOFF, runbook=units)
