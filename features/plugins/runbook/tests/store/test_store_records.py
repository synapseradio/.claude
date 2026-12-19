"""`record add`, `record set`, `record drop`, `record list`, `tools`, and `waves`: `command-line.md` sections 3.11 to 3.15 and 3.18."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

TODAY = datetime.now(UTC).date().isoformat()


def unit(name: str, **fields: object) -> dict:
    return {
        "kind": "unit",
        "name": name,
        "changes": f"Builds {name}.",
        "owns": [f"src/meter/{name}.ts"],
        **fields,
    }


def add(cli, runbook: Path, data: dict) -> str:
    return cli.ok("record add", data, runbook=runbook)["id"]


def test_record_add_gives_each_kind_its_id_and_starting_status(cli, runbook: Path) -> None:
    added = [
        ({"kind": "intent", "text": "Colours follow the terminal."}, "intent-1", "open"),
        (
            {
                "kind": "story",
                "text": "As a reader, I see colours.",
                "done_when": "bun test passes",
            },
            "story-1",
            None,
        ),
        (
            {"kind": "size", "question": "repos", "answer": "one", "fact": "one repository"},
            "size-1",
            None,
        ),
        (
            {"kind": "decision", "text": "Keep the fallback.", "source": "said"},
            "decision-1",
            "open",
        ),
        (
            {"kind": "must-verify", "text": "Bright black exists.", "check": "read the table"},
            "must-verify-1",
            "open",
        ),
        ({"kind": "must-determine", "text": "Which fallback?"}, "must-determine-1", "open"),
        ({"kind": "side", "text": "Fix the legend typo."}, "side-1", "running"),
        (
            {
                "kind": "contract",
                "name": "palette-api",
                "status": "fixed",
                "boundary": "palette to legend",
            },
            "palette-api",
            "fixed",
        ),
        (unit("palette"), "palette", None),
        ({"kind": "intent", "text": "A second intent."}, "intent-2", "open"),
    ]
    for data, expected_id, status in added:
        assert add(cli, runbook, data) == expected_id
        assert cli.state(runbook)["records"][-1].get("status") == status, expected_id


def test_record_add_fills_a_known_records_date_and_a_tool_records_source(
    cli, runbook: Path
) -> None:
    add(
        cli,
        runbook,
        {"kind": "known", "text": "The table has 16 rows.", "source": "src/meter/table.ts"},
    )
    add(cli, runbook, {"kind": "tool", "job": "asking", "text": "the asking tool"})
    known, tool = cli.ok("record list", runbook=runbook)["records"]
    assert known["read_on"] == TODAY
    assert tool["source"] == "found"


def test_record_add_refuses_a_name_already_taken_at_any_depth(cli, runbook: Path) -> None:
    add(cli, runbook, unit("meter-colours"))
    add(cli, runbook, unit("palette", parent="meter-colours"))
    result = cli(
        "record add",
        {"kind": "contract", "name": "palette", "status": "open", "boundary": "b"},
        runbook=runbook,
    )
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "id_taken", "id": "palette"},
    )


def test_record_add_refuses_a_parent_that_names_no_unit(cli, runbook: Path) -> None:
    result = cli("record add", unit("palette", parent="meter-colours"), runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "record_missing", "id": "meter-colours"},
    )
    assert not (runbook / "units").exists()


def test_record_add_refuses_a_second_answer_to_one_size_question(cli, runbook: Path) -> None:
    add(
        cli,
        runbook,
        {"kind": "size", "question": "sessions", "answer": "one", "fact": "one sitting"},
    )
    result = cli(
        "record add",
        {"kind": "size", "question": "sessions", "answer": "several", "fact": "f"},
        runbook=runbook,
    )
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "size_exists", "id": "size-1"},
    )


@pytest.mark.parametrize(
    ("data", "field"),
    [
        ({"kind": "size", "question": "repos", "answer": "two", "fact": "f"}, "answer"),
        ({"kind": "decision", "text": "t", "source": "heard"}, "source"),
        ({"kind": "known", "text": "t", "source": "s", "read_on": "19 Dec"}, "read_on"),
        (unit("palette", owns=[]), "owns"),
    ],
)
def test_record_add_refuses_a_value_outside_its_row(
    cli, runbook: Path, data: dict, field: str
) -> None:
    result = cli("record add", data, runbook=runbook)
    assert (result.code, result.response) == (
        2,
        {"ok": False, "reason": "field_invalid", "field": field},
    )


def test_record_set_changes_fields_and_replaces_arrays(cli, runbook: Path) -> None:
    add(cli, runbook, unit("palette", provides=["palette-api"]))
    response = cli.ok(
        "record set",
        {"id": "palette", "changes": "Move the table.", "provides": []},
        runbook=runbook,
    )
    assert response == {"ok": True, "id": "palette", "status": None, "created": []}
    stored = cli.state(runbook)["records"][0]
    assert (stored["changes"], stored["provides"]) == ("Move the table.", [])


@pytest.mark.parametrize(
    ("added", "change", "stored"),
    [
        (
            {"kind": "intent", "text": "t"},
            {"status": "confirmed", "confirmed_by": {"who": "the user", "words": "yes, that"}},
            {"status": "confirmed", "confirmed_by": {"who": "the user", "words": "yes, that"}},
        ),
        (
            {"kind": "decision", "text": "t", "source": "said"},
            {"status": "confirmed"},
            {"status": "confirmed"},
        ),
        (
            {"kind": "contract", "name": "palette-api", "status": "open", "boundary": "b"},
            {"status": "fixed"},
            {"status": "fixed"},
        ),
        (
            {"kind": "side", "text": "t"},
            {"status": "landed", "commit": {"sha": "9d3e7aa", "subject": "fix the legend"}},
            {"status": "landed", "commit": {"sha": "9d3e7aa", "subject": "fix the legend"}},
        ),
    ],
)
def test_record_set_makes_a_status_move_and_stores_its_evidence(
    cli, runbook: Path, added: dict, change: dict, stored: dict
) -> None:
    record_id = add(cli, runbook, added)
    response = cli.ok("record set", {"id": record_id, **change}, runbook=runbook)
    assert (response["status"], response["created"]) == (stored["status"], [])
    record = cli.state(runbook)["records"][0]
    assert {key: record[key] for key in stored} == stored


def test_record_set_reopening_an_intent_removes_its_confirmation(cli, runbook: Path) -> None:
    add(cli, runbook, {"kind": "intent", "text": "t"})
    cli.ok(
        "record set",
        {"id": "intent-1", "status": "confirmed", "confirmed_by": {"who": "u", "words": "w"}},
        runbook=runbook,
    )
    cli.ok("record set", {"id": "intent-1", "status": "open"}, runbook=runbook)
    assert "confirmed_by" not in cli.state(runbook)["records"][0]


def test_record_set_checking_a_must_verify_creates_a_known_record(cli, runbook: Path) -> None:
    add(cli, runbook, {"kind": "must-verify", "text": "Bright black exists.", "check": "read it"})
    response = cli.ok(
        "record set",
        {
            "id": "must-verify-1",
            "status": "checked",
            "known": {"text": "Row 8 is bright black.", "source": "src/meter/table.ts:8"},
        },
        runbook=runbook,
    )
    assert response == {
        "ok": True,
        "id": "must-verify-1",
        "status": "checked",
        "created": ["known-1"],
    }
    known = cli.state(runbook)["records"][1]
    assert known == {
        "kind": "known",
        "id": "known-1",
        "text": "Row 8 is bright black.",
        "source": "src/meter/table.ts:8",
        "read_on": TODAY,
    }


def test_record_set_answering_a_must_determine_creates_a_confirmed_decision(
    cli, runbook: Path
) -> None:
    add(cli, runbook, {"kind": "must-determine", "text": "Which fallback?"})
    response = cli.ok(
        "record set",
        {
            "id": "must-determine-1",
            "status": "answered",
            "decision": {"text": "Keep sixteen colours."},
        },
        runbook=runbook,
    )
    assert response["created"] == ["decision-1"]
    decision = cli.state(runbook)["records"][1]
    assert (decision["status"], decision["source"], decision["text"]) == (
        "confirmed",
        "said",
        "Keep sixteen colours.",
    )


@pytest.mark.parametrize(
    ("added", "change", "expected"),
    [
        ({"kind": "intent", "text": "t"}, {}, (2, {"reason": "field_missing", "field": "status"})),
        (
            {"kind": "intent", "text": "t"},
            {"done_when": "x"},
            (2, {"reason": "field_unknown", "field": "done_when"}),
        ),
        (
            {"kind": "intent", "text": "t"},
            {"status": "fixed"},
            (2, {"reason": "field_invalid", "field": "status"}),
        ),
        (
            {"kind": "intent", "text": "t"},
            {"status": "confirmed"},
            (2, {"reason": "field_missing", "field": "confirmed_by"}),
        ),
        (
            {"kind": "decision", "text": "t", "source": "said"},
            {"commit": {"sha": "a", "subject": "b"}},
            (2, {"reason": "field_unknown", "field": "commit"}),
        ),
        (
            {"kind": "decision", "text": "t", "source": "said"},
            {"status": "open"},
            (1, {"reason": "status_move_made", "id": "decision-1", "status": "open"}),
        ),
    ],
)
def test_record_set_refuses_a_change_its_kind_does_not_allow(
    cli, runbook: Path, added: dict, change: dict, expected: tuple
) -> None:
    record_id = add(cli, runbook, added)
    before = (runbook / "state.json").read_bytes()
    result = cli("record set", {"id": record_id, **change}, runbook=runbook)
    assert (result.code, result.response) == (expected[0], {"ok": False, **expected[1]})
    assert (runbook / "state.json").read_bytes() == before


def test_record_set_refuses_an_id_no_record_has(cli, runbook: Path) -> None:
    result = cli("record set", {"id": "story-9", "text": "t"}, runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "record_missing", "id": "story-9"},
    )


def test_record_set_refuses_a_parent_under_the_unit_itself(cli, runbook: Path) -> None:
    add(cli, runbook, unit("meter-colours"))
    add(cli, runbook, unit("palette", parent="meter-colours"))
    for parent in ("meter-colours", "palette"):
        target = "meter-colours"
        result = cli("record set", {"id": target, "parent": parent}, runbook=runbook)
        assert (result.code, result.response) == (
            1,
            {"ok": False, "reason": "parent_cycle", "id": target},
        )
    result = cli("record set", {"id": "palette", "parent": "legend"}, runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "record_missing", "id": "legend"},
    )


def test_record_set_moves_a_unit_with_everything_under_it(cli, runbook: Path) -> None:
    add(cli, runbook, unit("meter-colours"))
    add(cli, runbook, unit("palette"))
    add(cli, runbook, unit("swatch", parent="palette"))
    cli.ok("unit note", {"unit": "swatch", "note": "Swatches stay square."}, runbook=runbook)
    cli.ok("record set", {"id": "palette", "parent": "meter-colours"}, runbook=runbook)
    moved = runbook / "units/meter-colours/units/palette"
    assert (moved / "units/swatch/notes.md").is_file()
    assert not (runbook / "units/palette").exists()
    cli.ok("record set", {"id": "palette", "parent": None}, runbook=runbook)
    assert (runbook / "units/palette/units/swatch/notes.md").is_file()
    assert "parent" not in cli.state(runbook)["records"][1]


def test_record_drop_removes_the_record_and_a_units_directory(cli, runbook: Path) -> None:
    add(cli, runbook, {"kind": "assumed", "text": "t", "evidence": "e"})
    add(cli, runbook, unit("palette"))
    assert cli.ok("record drop", {"id": "assumed-1"}, runbook=runbook) == {"ok": True}
    cli.ok("record drop", {"id": "palette"}, runbook=runbook)
    assert cli.ok("record list", runbook=runbook)["records"] == []
    assert not (runbook / "units").exists()
    assert cli.state(runbook)["events"] == []


def test_record_drop_refuses_a_unit_that_holds_units_or_has_files(cli, runbook: Path) -> None:
    add(cli, runbook, unit("meter-colours"))
    add(cli, runbook, unit("palette", parent="meter-colours"))
    result = cli("record drop", {"id": "meter-colours"}, runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "unit_has_units", "unit": "meter-colours", "units": ["palette"]},
    )
    cli.ok("context put", {"unit": "palette", "name": "table.tsv"}, runbook=runbook, body="8\n")
    result = cli("record drop", {"id": "palette"}, runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "unit_has_files", "unit": "palette"},
    )
    result = cli("record drop", {"id": "story-1"}, runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "record_missing", "id": "story-1"},
    )


def test_record_list_prints_every_record_in_the_order_added(cli, runbook: Path) -> None:
    add(cli, runbook, unit("palette"))
    add(cli, runbook, {"kind": "intent", "text": "t"})
    records = cli.ok("record list", runbook=runbook)["records"]
    assert [r["id"] for r in records] == ["palette", "intent-1"]
    assert records[0] == {
        "kind": "unit",
        "id": "palette",
        "changes": "Builds palette.",
        "owns": ["src/meter/palette.ts"],
    }


def test_tools_records_the_repository_and_one_tool_record_per_finding(cli, runbook: Path) -> None:
    other = cli.repository("term-lib")
    (other / "Makefile").write_text("check:\n\ttrue\n")
    first = cli.ok("tools", {"path": str(other)}, runbook=runbook)
    assert first["repository"]["root"] == str(other.resolve())
    assert first["repository"]["primary"] == str(other.resolve())
    tools = [r for r in cli.state(runbook)["records"] if r["kind"] == "tool"]
    runners = [t for t in tools if t["job"] == "task_runner"]
    assert [t["text"].split(";")[0] for t in runners] == ["make"]
    assert first["tools"] == [t["id"] for t in tools]
    again = cli.ok("tools", {"path": str(other)}, runbook=runbook)
    assert again["tools"] == first["tools"]
    roots = [r["root"] for r in cli.state(runbook)["repositories"]]
    assert roots == [str((cli.root / "repo").resolve()), str(other.resolve())]


def test_tools_refuses_a_path_that_is_no_directory(cli, runbook: Path) -> None:
    missing = cli.root / "nowhere"
    result = cli("tools", {"path": str(missing)}, runbook=runbook)
    assert (result.code, result.response) == (
        3,
        {"ok": False, "reason": "path_unreadable", "path": str(missing)},
    )


def test_waves_orders_leaves_by_their_own_and_their_ancestors_waits(cli, runbook: Path) -> None:
    add(cli, runbook, unit("tokens"))
    add(cli, runbook, unit("meter-colours", waits=[{"unit": "tokens", "needs": "the token type"}]))
    add(cli, runbook, unit("palette", parent="meter-colours"))
    add(
        cli,
        runbook,
        unit(
            "legend",
            parent="meter-colours",
            waits=[{"unit": "palette", "needs": "the palette module"}],
        ),
    )
    response = cli.ok("waves", runbook=runbook)
    assert response["waves"] == [["tokens"], ["palette"], ["legend"]]
    assert (response["widest"], response["longest"]) == (1, 3)
    assert cli.state(runbook)["waves"]["waves"] == response["waves"]


def test_waves_matches_the_same_leaves_stored_top_level(cli, tmp_path: Path) -> None:
    nested = cli.open("nested")
    add(cli, nested, unit("tokens"))
    add(cli, nested, unit("meter-colours", waits=[{"unit": "tokens", "needs": "types"}]))
    add(cli, nested, unit("palette", parent="meter-colours"))
    add(cli, nested, unit("legend", parent="meter-colours"))
    flat = cli.open("flat", cli.root / "repo")
    add(cli, flat, unit("tokens"))
    add(cli, flat, unit("palette", waits=[{"unit": "tokens", "needs": "types"}]))
    add(cli, flat, unit("legend", waits=[{"unit": "tokens", "needs": "types"}]))
    assert cli.ok("waves", runbook=nested)["waves"] == cli.ok("waves", runbook=flat)["waves"]


def test_waves_counts_a_wait_on_a_unit_that_holds_units_as_one_on_each_leaf(
    cli, runbook: Path
) -> None:
    add(cli, runbook, unit("meter-colours"))
    add(cli, runbook, unit("palette", parent="meter-colours"))
    add(cli, runbook, unit("swatch", parent="meter-colours"))
    add(cli, runbook, unit("legend", waits=[{"unit": "meter-colours", "needs": "both modules"}]))
    assert cli.ok("waves", runbook=runbook)["waves"] == [["palette", "swatch"], ["legend"]]


def test_waves_refuses_a_run_book_without_units(cli, runbook: Path) -> None:
    result = cli("waves", runbook=runbook)
    assert (result.code, result.response) == (1, {"ok": False, "reason": "no_unit"})


@pytest.mark.parametrize(
    ("units", "problem"),
    [
        (
            [unit("palette", waits=[{"unit": "tokens", "needs": "n"}])],
            {"code": "wait_names_no_unit", "unit": "palette", "waits_on": "tokens"},
        ),
        (
            [unit("palette", provides=["palette-api"])],
            {"code": "contract_not_recorded", "unit": "palette", "contract": "palette-api"},
        ),
        (
            [
                unit("palette", waits=[{"unit": "legend", "needs": "n"}]),
                unit("legend", waits=[{"unit": "palette", "needs": "n"}]),
            ],
            {"code": "units_cycle", "units": ["legend", "palette"]},
        ),
        (
            [
                unit("meter-colours"),
                unit(
                    "palette",
                    parent="meter-colours",
                    waits=[{"unit": "meter-colours", "needs": "n"}],
                ),
            ],
            {"code": "units_cycle", "units": ["palette"]},
        ),
        (
            [
                unit("palette", owns=["src/meter/render.tsx#colours"]),
                unit("legend", owns=["src/meter/render.tsx"]),
            ],
            {
                "code": "path_owned_twice",
                "units": ["legend", "palette"],
                "path": "src/meter/render.tsx",
            },
        ),
    ],
)
def test_waves_refuses_records_whose_waves_do_not_hold(
    cli, runbook: Path, units: list[dict], problem: dict
) -> None:
    for data in units:
        add(cli, runbook, data)
    before = cli.state(runbook)
    result = cli("waves", runbook=runbook)
    assert (result.code, result.response) == (
        1,
        {"ok": False, "reason": "waves_problems", "problems": [problem]},
    )
    assert cli.state(runbook) == before


def test_waves_lets_an_open_contract_order_its_consumer_after_its_provider(
    cli, runbook: Path
) -> None:
    add(
        cli, runbook, {"kind": "contract", "name": "palette-api", "status": "open", "boundary": "b"}
    )
    add(
        cli,
        runbook,
        unit("palette", provides=["palette-api"], owns=["src/meter/render.tsx#colours"]),
    )
    add(
        cli,
        runbook,
        unit(
            "legend",
            consumes=["palette-api"],
            owns=["src/meter/render.tsx#legend", "src/meter/render.tsx#colours"],
        ),
    )
    response = cli.ok("waves", runbook=runbook)
    assert response["waves"] == [["palette"], ["legend"]]
    assert response["open_contracts"] == [{"name": "palette-api", "frees": ["legend"]}]
    assert response["hotspots"] == [
        {"path": "src/meter/render.tsx", "units": ["palette", "legend"]}
    ]


APPROVED_WRITES = [
    ("record add", {"kind": "intent", "text": "t"}, None),
    ("record set", {"id": "palette", "changes": "c"}, None),
    ("record drop", {"id": "palette"}, None),
    ("plan set", {"title": "t"}, None),
    (
        "worker set",
        {
            "name": "w",
            "role": "researcher",
            "agent_type": "a",
            "model": "m",
            "effort": "e",
            "work": "w",
            "wave": 1,
        },
        None,
    ),
    ("worker drop", {"name": "w"}, None),
    ("document put", {"name": "alignment.md"}, "text\n"),
]


def test_the_approved_stage_closes_record_plan_worker_and_document_writes(
    cli, runbook: Path
) -> None:
    add(cli, runbook, unit("palette"))
    planning = cli.state(runbook)["planning"]
    cli.set_state(runbook, planning={**planning, "stage": "approved"})
    for command, data, body in [
        *APPROVED_WRITES,
        ("tools", {"path": str(cli.root / "repo")}, None),
    ]:
        before = cli.tree(runbook)
        result = cli(command, data, runbook=runbook, body=body)
        assert (result.code, result.response) == (
            1,
            {"ok": False, "reason": "stage_closed", "stage": "approved"},
        ), command
        assert cli.tree(runbook) == before, command


def test_the_published_stage_accepts_record_plan_worker_and_document_writes(
    cli, runbook: Path
) -> None:
    add(cli, runbook, unit("palette"))
    add(cli, runbook, unit("legend"))
    planning = cli.state(runbook)["planning"]
    cli.set_state(runbook, planning={**planning, "stage": "published"})
    for command, data, body in APPROVED_WRITES:
        assert cli(command, data, runbook=runbook, body=body).code == 0, command
