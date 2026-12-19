"""The run book's tree: `command-line.md` section 1.6, and checks 6, 7, 9, 11, 12, and 15 of section 8."""

import json
from pathlib import Path

TOP = ("plan-documents/", "units/", "questions/", "handoffs/", "logs/")


def unit(name: str, **fields: object) -> dict:
    return {
        "kind": "unit",
        "name": name,
        "changes": f"Builds {name}.",
        "owns": [f"src/meter/{name}.ts"],
        **fields,
    }


def open_at(cli, repo: Path, template: str) -> Path:
    data = {
        "name": "usage-meter",
        "directory": str(repo),
        "home_template": template,
        "plugin_data": str(cli.data),
    }
    return Path(cli.ok("open", data)["runbook"])


def fill(cli, runbook: Path) -> list:
    """One fixed sequence holding every command that creates a file; every response it got."""
    source = cli.root / "swatch-tests.log"
    source.write_text("4 pass, 0 fail\n")
    calls = [
        ("record add", unit("meter-colours"), None),
        ("record add", unit("palette", parent="meter-colours"), None),
        ("record add", unit("swatch", parent="palette"), None),
        ("record add", unit("legend"), None),
        ("unit note", {"unit": "swatch", "note": "Swatches stay square."}, None),
        ("context put", {"unit": "swatch", "name": "fallback.tsv"}, "8\tbright-black\n"),
        ("log put", {"unit": "swatch", "name": "swatch-tests.log", "source": str(source)}, None),
        ("log put", {"name": "suite.log", "source": str(source)}, None),
        ("document put", {"name": "alignment.md"}, "Truecolor sits beside the fallback.\n"),
        (
            "worker set",
            {
                "name": "contrast-reader",
                "role": "researcher",
                "agent_type": "general-purpose",
                "model": "sonnet",
                "effort": "low",
                "work": "Finds the contrast of bright black.",
                "wave": 1,
            },
            None,
        ),
        ("answer put", {"worker": "contrast-reader"}, "4.6 to 1.\n"),
        ("plan set", {"sessions": [{"name": "first-half", "units": ["meter-colours"]}]}, None),
        (
            "handoff write",
            {
                "session": "first-half",
                "starts_at": "legend",
                "landed": [],
                "state": "none",
                "waiting_on": "none",
                "learned": [],
                "changed": [],
                "open": [],
                "first_step": "runbook status",
            },
            None,
        ),
    ]
    results = []
    for command, data, body in calls:
        result = cli(command, data, runbook=runbook, body=body)
        assert result.code == 0, (command, result.stdout)
        results.append(result)
    results.append(cli("status", runbook=runbook))
    return results


SWATCH = "units/meter-colours/units/palette/units/swatch/"
EXPECTED_TREE = sorted(
    [
        "handoffs/",
        "handoffs/first-half.md",
        "logs/",
        "logs/coordinator-log.md",
        "logs/suite.log",
        "plan-documents/",
        "plan-documents/alignment.md",
        "plan-documents/readiness.md",
        "plan.md",
        "questions/",
        "questions/contrast-reader/",
        "questions/contrast-reader/answer.md",
        "questions/contrast-reader/question.md",
        "state.json",
        "units/",
        "units/legend/",
        "units/legend/unit.md",
        "units/meter-colours/",
        "units/meter-colours/unit.md",
        "units/meter-colours/units/",
        "units/meter-colours/units/palette/",
        "units/meter-colours/units/palette/unit.md",
        "units/meter-colours/units/palette/units/",
        SWATCH,
        SWATCH + "context/",
        SWATCH + "context/fallback.tsv",
        SWATCH + "logs/",
        SWATCH + "logs/swatch-tests.log",
        SWATCH + "notes.md",
        SWATCH + "unit.md",
    ]
)


def paths_in(value: object) -> list[str]:
    if isinstance(value, dict):
        return [p for entry in value.values() for p in paths_in(entry)]
    if isinstance(value, list):
        return [p for entry in value for p in paths_in(entry)]
    return [value] if isinstance(value, str) and value.startswith("/") else []


def test_one_sequence_of_calls_yields_one_tree_whatever_the_home(cli) -> None:
    repo = cli.repository("term-app")
    first = open_at(cli, repo, "{data}/one/{plan}.runbook")
    second = open_at(cli, repo, "~/two/{project}/{plan}.runbook")
    assert first != second
    fill(cli, first)
    fill(cli, second)
    assert cli.tree(first) == cli.tree(second) == EXPECTED_TREE


def test_every_path_a_response_names_sits_in_one_of_the_five_directories(
    cli, runbook: Path
) -> None:
    results = fill(cli, runbook)
    named = [p for result in results for p in paths_in(result.response)]
    inside = [
        Path(p).relative_to(runbook)
        for p in named
        if Path(p).is_relative_to(runbook) and Path(p) != runbook
    ]
    assert inside
    for relative in inside:
        text = f"{relative}/" if (runbook / relative).is_dir() else str(relative)
        assert text in ("plan.md", "") or text.startswith(TOP), text
    for relative in cli.tree(runbook):
        assert relative in ("plan.md", "state.json") or relative.startswith(TOP), relative


def test_a_unit_named_by_its_bare_name_keeps_its_files_at_its_depth(cli, runbook: Path) -> None:
    fill(cli, runbook)
    swatch = runbook / SWATCH
    assert sorted(str(p.relative_to(swatch)) for p in swatch.rglob("*") if p.is_file()) == [
        "context/fallback.tsv",
        "logs/swatch-tests.log",
        "notes.md",
        "unit.md",
    ]


def test_a_unit_moved_under_a_parent_matches_one_added_there(cli) -> None:
    repo = cli.repository("term-app")
    added = open_at(cli, repo, "{data}/added/{plan}.runbook")
    moved = open_at(cli, repo, "{data}/moved/{plan}.runbook")
    for runbook, palette in (
        (added, unit("palette", parent="meter-colours")),
        (moved, unit("palette")),
    ):
        cli.ok("record add", unit("meter-colours"), runbook=runbook)
        cli.ok("record add", palette, runbook=runbook)
        cli.ok("unit note", {"unit": "palette", "note": "Bright black stays."}, runbook=runbook)
        cli.ok("context put", {"unit": "palette", "name": "table.tsv"}, runbook=runbook, body="8\n")
    cli.ok("record set", {"id": "palette", "parent": "meter-colours"}, runbook=moved)
    assert cli.tree(added) == cli.tree(moved)
    assert "units/palette/" not in cli.tree(moved)


def test_a_file_placed_by_hand_appears_in_no_response(cli, runbook: Path) -> None:
    fill(cli, runbook)
    (runbook / "units/legend/context").mkdir()
    (runbook / "units/legend/context/stray.txt").write_text("placed by hand\n")
    (runbook / "plan-documents/stray.md").write_text("placed by hand\n")
    responses = [
        cli.ok("status", runbook=runbook),
        cli.ok("unit read", {"unit": "legend"}, runbook=runbook),
        cli.ok("worker read", {"name": "contrast-reader"}, runbook=runbook),
    ]
    assert "stray" not in json.dumps(responses)
