"""Units that hold units: where their files sit, their waves, their gaps, and what their readers find."""

from pathlib import Path

from conftest import Cli
from plans import COORDINATED, RESEARCHER, SETTLED, size, unit, worked_unit, worker


def unit_file(runbook: Path, *chain: str) -> Path:
    """Where the design puts the file of the unit at the end of `chain`, outermost unit first."""
    directory = runbook / "units" / chain[0]
    for name in chain[1:]:
        directory = directory / "units" / name
    return directory / "unit.md"


def test_cutting_a_unit_into_units_keeps_one_plan_and_moves_files_with_the_unit(cli: Cli) -> None:
    runbook = cli.plan(
        [
            ("record add", unit("meter-colours", owns=["src/meter/palette.ts"])),
            ("record add", unit("legend-panel", owns=["src/meter/legend.ts"])),
            ("record add", unit("palette", parent="meter-colours", owns=["src/meter/palette.ts"])),
            ("record add", unit("swatch", parent="palette", owns=["src/meter/palette.ts"])),
        ]
    )

    swatch = cli.ok("unit read", {"unit": "swatch"}, runbook=runbook)
    assert swatch["ancestors"] == ["meter-colours", "palette"]
    assert Path(swatch["file"]) == unit_file(runbook, "meter-colours", "palette", "swatch")
    assert Path(swatch["file"]).is_file()
    assert cli.ok("unit read", {"unit": "palette"}, runbook=runbook)["units"] == ["swatch"]

    code, response = cli.refused(
        "record add", unit("swatch", parent="legend-panel"), runbook=runbook
    )
    assert (code, response["reason"], response["id"]) == (1, "id_taken", "swatch")

    cli.ok("record set", {"id": "palette", "parent": "legend-panel"}, runbook=runbook)
    swatch = cli.ok("unit read", {"unit": "swatch"}, runbook=runbook)
    assert swatch["ancestors"] == ["legend-panel", "palette"]
    assert Path(swatch["file"]) == unit_file(runbook, "legend-panel", "palette", "swatch")
    assert Path(swatch["file"]).is_file()
    assert not unit_file(runbook, "meter-colours", "palette").parent.exists()
    assert cli.ok("unit read", {"unit": "meter-colours"}, runbook=runbook)["units"] == []

    cli.ok("record set", {"id": "swatch", "parent": None}, runbook=runbook)
    swatch = cli.ok("unit read", {"unit": "swatch"}, runbook=runbook)
    assert swatch["ancestors"] == []
    assert Path(swatch["file"]) == unit_file(runbook, "swatch")
    assert Path(swatch["file"]).is_file()
    assert not unit_file(runbook, "legend-panel", "palette", "swatch").parent.exists()


def test_each_unit_lands_in_the_earliest_wave_its_waits_allow_at_every_depth(cli: Cli) -> None:
    def leaf(
        name: str, *, parent: str | None = None, waits: list[str] | None = None
    ) -> tuple[str, dict]:
        fields: dict = {
            "waits": [{"unit": other, "needs": f"{other}'s files"} for other in waits or []]
        }
        if parent:
            fields["parent"] = parent
        return "record add", unit(name, **fields)

    runbook = cli.plan(
        [
            leaf("other", waits=["panel"]),
            leaf("base"),
            leaf("free"),
            leaf("panel", waits=["base"]),
            leaf("swatch", parent="panel"),
            leaf("badge", parent="panel"),
            leaf("frame", parent="panel", waits=["swatch"]),
            leaf("edge", parent="frame"),
            leaf("sidecar", parent="frame"),
            leaf("trim", parent="frame", waits=["edge"]),
        ]
    )

    waves = cli.ok("waves", runbook=runbook)["waves"]

    assert [sorted(wave) for wave in waves] == [
        ["base", "free"],
        ["badge", "swatch"],
        ["edge", "sidecar"],
        ["trim"],
        ["other"],
    ]


def test_validate_reports_every_gap_of_a_plan_at_once_and_passes_once_they_are_repaired(
    cli: Cli,
) -> None:
    runbook = cli.plan(COORDINATED)
    legend_worker = worker("legend-worker", ["legend"])
    palette_owns = ["src/meter/palette.ts", "src/meter/index.ts"]

    cli.ok("worker drop", {"name": "legend-worker"}, runbook=runbook)
    cli.ok("record set", {"id": "palette", "owns": ["src/meter/swatches.ts"]}, runbook=runbook)
    cli.ok("worker set", {**RESEARCHER, "consumed_by": "caption"}, runbook=runbook)

    code, response = cli.refused("validate", runbook=runbook)
    assert (code, response["reason"]) == (1, "validation_problems")
    assert sorted(response["problems"], key=lambda problem: problem["code"]) == [
        {"code": "consumer_unknown", "worker": "contrast-reader", "unit": "caption"},
        {"code": "owns_outside_parent", "unit": "palette", "path": "src/meter/swatches.ts"},
        {"code": "unit_without_worker", "unit": "legend"},
    ]

    cli.ok("worker set", legend_worker, runbook=runbook)
    cli.ok("record set", {"id": "palette", "owns": palette_owns}, runbook=runbook)
    cli.ok("worker set", RESEARCHER, runbook=runbook)
    cli.ok("validate", runbook=runbook)


def test_an_executor_finds_each_stored_text_in_the_plan_or_its_unit_file(cli: Cli) -> None:
    in_plan = {
        "title": "Swatch ramp for the usage meter",
        "goal": "The meter ramps each swatch from the terminal's own sixteen colours.",
        "story text": "A reader sees each swatch step brighter than the one before.",
        "story done_when": "bun test src/meter/ramp.test.ts passes",
        "story check result": "ramp suite reports 0 fail",
        "story check false_pass": "a ramp test that never reads the swatch table",
        "perspective": "someone who dims their terminal at night",
        "task": "Cut the swatch ramp out of the render file and test its steps.",
        "starting_state": "the trunk with the ramp still inside render.tsx",
        "constraints": "Leave every file outside src/meter alone.",
        "invitations": "Say where two steps look alike.",
        "tooling command": "bun x tsc --noEmit",
        "suite result": "ramp-wide suite passes with 0 fail",
        "unit makes_true": "Every swatch of the meter steps through the ramp.",
        "worker work": "Carries the ramp into its own module.",
        "decision text": "Steps are spaced by eye, not by a formula.",
        "decision where": "said in the review of the old render file",
        "contract statement": "export function step(index: number): string",
        "contract data": "a step index goes in and a colour name comes out",
        "wave ends_when": "the ramp module lands on the trunk",
    }
    in_leaf_file = {
        "owns": "src/meter/ramp.ts",
        "behavior": "the ramp steps brighter, seen in ramp.test.ts",
        "owes": "a table of the steps beside the module",
        "known_in_advance": "Step four and step five read alike on a dim terminal.",
        "settle": "whether the table sits in a constant or a function",
        "delegates": "The contrast check goes to a reader of the terminal's docs.",
        "summary": "the ramp module and its steps",
        "check result": "ramp module tests pass with 0 fail",
        "hook_runs": "a formatter, a linter and the type check",
        "commit_rule": "One commit per module, hooks run.",
    }
    in_holder_file = {"held unit makes_true": "Each step of the ramp keeps its own colour."}
    runbook = cli.plan(
        [
            *SETTLED,
            size("isolation", "one-at-a-time"),
            (
                "record add",
                {
                    "kind": "decision",
                    "text": in_plan["decision text"],
                    "source": "said",
                    "where": in_plan["decision where"],
                },
            ),
            (
                "record add",
                {
                    "kind": "contract",
                    "name": "ramp-api",
                    "status": "fixed",
                    "boundary": "between the ramp module and the render file",
                    "declared_in": "src/meter/ramp.ts",
                    "statement": in_plan["contract statement"],
                    "data": in_plan["contract data"],
                },
            ),
            (
                "record add",
                unit("meter", makes_true=in_plan["unit makes_true"], owns=["src/meter/ramp.ts"]),
            ),
            (
                "record add",
                worked_unit(
                    "ramp",
                    parent="meter",
                    owns=[in_leaf_file["owns"]],
                    makes_true=in_holder_file["held unit makes_true"],
                    behaviors=[in_leaf_file["behavior"]],
                    owes=in_leaf_file["owes"],
                    known_in_advance=in_leaf_file["known_in_advance"],
                    settle=in_leaf_file["settle"],
                    delegates=in_leaf_file["delegates"],
                    provides=["ramp-api"],
                ),
            ),
            (
                "record add",
                worked_unit(
                    "view",
                    parent="meter",
                    owns=["src/meter/view.ts"],
                    consumes=["ramp-api"],
                    waits=[{"unit": "ramp", "needs": "the ramp module"}],
                ),
            ),
            (
                "worker set",
                worker(
                    "ramp-worker",
                    ["ramp"],
                    work=in_plan["worker work"],
                    summary=in_leaf_file["summary"],
                    checks={
                        "command": "bun test src/meter",
                        "result": in_leaf_file["check result"],
                    },
                    hook_runs=in_leaf_file["hook_runs"],
                    commit_rule=in_leaf_file["commit_rule"],
                ),
            ),
            (
                "record set",
                {
                    "id": "story-1",
                    "text": in_plan["story text"],
                    "done_when": in_plan["story done_when"],
                },
            ),
            (
                "record set",
                {
                    "id": "story-1",
                    "check": {
                        "command": "bun test src/meter/ramp.test.ts",
                        "result": in_plan["story check result"],
                        "false_pass": in_plan["story check false_pass"],
                    },
                },
            ),
            (
                "plan set",
                {
                    "title": in_plan["title"],
                    "goal": in_plan["goal"],
                    "perspective": in_plan["perspective"],
                    "task": in_plan["task"],
                    "starting_state": in_plan["starting_state"],
                    "constraints": in_plan["constraints"],
                    "invitations": in_plan["invitations"],
                    "tooling": [
                        {
                            "command": in_plan["tooling command"],
                            "result": "clean",
                            "date": "2026-12-01",
                        }
                    ],
                    "suite": {"command": "bun test", "result": in_plan["suite result"]},
                    "early_stops": "none",
                    "contracts_none": "unused",
                    "coordinator_agent_type": "work-coordinator",
                    "finish": {"on_trunk": "bun test", "simplify": False, "suites": []},
                    "waves": [
                        {
                            "wave": 1,
                            "before": "nothing",
                            "create": [],
                            "ends_when": in_plan["wave ends_when"],
                        },
                        {
                            "wave": 2,
                            "before": "nothing",
                            "create": [],
                            "ends_when": "the view lands",
                        },
                    ],
                },
            ),
            ("waves", None),
        ]
    )

    plan = (runbook / "plan.md").read_text()
    leaf = unit_file(runbook, "meter", "ramp").read_text()
    holder = unit_file(runbook, "meter").read_text()

    for name, text in in_plan.items():
        assert text in plan, f"plan.md lacks the stored {name}"
    for name, text in in_leaf_file.items():
        assert text in leaf, f"the leaf's unit.md lacks the stored {name}"
    for name, text in in_holder_file.items():
        assert text in holder, f"the holder's unit.md lacks the stored {name}"
