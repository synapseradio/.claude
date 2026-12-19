"""`validate`: `command-line.md` section 3.8, one test per code."""

from pathlib import Path

from machine_plans import BRIEF_PLAN, LEAN_PLAN

BRIEF_WAVES = BRIEF_PLAN["waves"]


def problems(cli, runbook: Path) -> list[dict]:
    result = cli("validate", runbook=runbook)
    assert result.code == 1, result.stdout
    assert result.response["reason"] == "validation_problems"
    return result.response["problems"]


def test_a_complete_brief_plan_validates(cli, brief: Path) -> None:
    assert cli.ok("validate", runbook=brief) == {"ok": True}


def test_a_complete_lean_plan_validates(cli, lean: Path) -> None:
    assert cli.ok("validate", runbook=lean) == {"ok": True}


def test_a_plan_field_the_form_requires_is_reported(cli, plans, runbook: Path) -> None:
    plans.confirmed_intent(runbook)
    plans.story(runbook)
    plans.sizes(runbook, isolation=None)
    cli.ok(
        "record add",
        {"kind": "unit", "name": "palette", "changes": "x", "owns": ["src/meter/palette.ts"]},
        runbook=runbook,
    )
    lean_without_branch = {key: value for key, value in LEAN_PLAN.items() if key != "branch"}
    cli.ok("plan set", lean_without_branch, runbook=runbook)
    assert {"code": "plan_field_missing", "field": "branch"} in problems(cli, runbook)


def test_a_record_field_validate_requires_is_reported(cli, brief: Path) -> None:
    cli.ok("record add", {"kind": "story", "text": "x", "done_when": "y"}, runbook=brief)
    assert {"code": "record_field_missing", "id": "story-2", "field": "check"} in problems(
        cli, brief
    )


def test_a_worker_field_validate_requires_is_reported(cli, plans, brief: Path) -> None:
    cli.ok(
        "worker set",
        {
            "name": "meter-worker",
            "role": "worker",
            "agent_type": "general-purpose",
            "model": "sonnet",
            "effort": "medium",
            "work": "Builds the meter's colours.",
            "units": ["palette", "legend"],
            "summary": "the meter's colours",
            "checks": {"command": "bun test", "result": "0 fail"},
            "commit_rule": "One commit.",
        },
        runbook=brief,
    )
    assert {"code": "worker_field_missing", "worker": "meter-worker", "field": "hook_runs"} in (
        problems(cli, brief)
    )


def test_a_leaf_no_worker_holds_is_reported(cli, plans, brief: Path) -> None:
    plans.unit(brief, "swatch", ["src/meter/swatch.ts"])
    assert {"code": "unit_without_worker", "unit": "swatch"} in problems(cli, brief)


def test_a_leaf_two_workers_hold_is_reported(cli, plans, brief: Path) -> None:
    plans.worker(brief, "palette-worker", ["palette"])
    assert {
        "code": "unit_in_several_workers",
        "unit": "palette",
        "workers": ["meter-worker", "palette-worker"],
    } in problems(cli, brief)


def test_a_worker_naming_a_unit_and_its_ancestor_holds_its_leaf_once(
    cli, plans, brief: Path
) -> None:
    plans.unit(brief, "theme", ["src/meter/theme.ts"])
    plans.unit(brief, "tint", ["src/meter/theme.ts"], parent="theme")
    plans.worker(brief, "meter-worker", ["palette", "legend", "theme", "tint"])
    assert cli.ok("validate", runbook=brief) == {"ok": True}


def test_an_owned_path_outside_the_parents_is_reported(cli, plans, brief: Path) -> None:
    plans.unit(brief, "theme", ["src/meter/theme.ts#dark"])
    plans.unit(brief, "tint", ["src/meter/theme.ts#light"], parent="theme")
    assert {"code": "owns_outside_parent", "unit": "tint", "path": "src/meter/theme.ts#light"} in (
        problems(cli, brief)
    )


def test_a_parent_owning_the_whole_file_covers_a_region_of_it(cli, plans, brief: Path) -> None:
    plans.unit(brief, "theme", ["src/meter/theme.ts"])
    plans.unit(brief, "tint", ["src/meter/theme.ts#light"], parent="theme")
    plans.worker(brief, "meter-worker", ["palette", "legend", "theme"])
    assert cli.ok("validate", runbook=brief) == {"ok": True}


def test_a_wave_without_steps_is_reported(cli, brief: Path) -> None:
    cli.ok("plan set", {"waves": BRIEF_WAVES[:1]}, runbook=brief)
    assert {"code": "wave_steps_missing", "wave": 2} in problems(cli, brief)


def test_steps_for_a_wave_the_order_lacks_are_reported(cli, brief: Path) -> None:
    extra = {"wave": 3, "before": "nothing", "create": [], "ends_when": "never"}
    cli.ok("plan set", {"waves": [*BRIEF_WAVES, extra]}, runbook=brief)
    assert {"code": "wave_steps_unknown", "wave": 3} in problems(cli, brief)


def test_a_researcher_consumed_by_no_unit_is_reported(cli, brief: Path) -> None:
    cli.ok(
        "worker set",
        {
            "name": "contrast-research",
            "role": "researcher",
            "agent_type": "general-purpose",
            "model": "sonnet",
            "effort": "medium",
            "work": "Finds the contrast floor.",
            "wave": 1,
            "summary": "the contrast floor",
            "question": "Which contrast ratio do terminals hold?",
            "consumed_by": "gauge",
        },
        runbook=brief,
    )
    assert {"code": "consumer_unknown", "worker": "contrast-research", "unit": "gauge"} in (
        problems(cli, brief)
    )


def test_a_session_naming_no_unit_is_reported(cli, brief: Path) -> None:
    cli.ok("plan set", {"sessions": [{"name": "first", "units": ["gauge"]}]}, runbook=brief)
    assert {"code": "session_unit_unknown", "session": "first", "unit": "gauge"} in problems(
        cli, brief
    )


def test_a_leaf_no_session_holds_is_reported(cli, brief: Path) -> None:
    cli.ok("record set", {"id": "size-2", "answer": "several"}, runbook=brief)
    cli.ok("plan set", {"sessions": [{"name": "first", "units": ["palette"]}]}, runbook=brief)
    assert {"code": "unit_without_session", "unit": "legend"} in problems(cli, brief)


def test_a_repository_without_its_block_is_reported(cli, brief: Path) -> None:
    cli.ok("record set", {"id": "size-1", "answer": "several"}, runbook=brief)
    root = cli.state(brief)["repositories"][0]["root"]
    assert {"code": "repository_block_missing", "root": root} in problems(cli, brief)


def test_waves_that_do_not_hold_are_reported(cli, brief: Path) -> None:
    cli.ok(
        "record set",
        {"id": "legend", "waits": [{"unit": "gauge", "needs": "the gauge"}]},
        runbook=brief,
    )
    assert {
        "code": "waves_problem",
        "problem": {"code": "wait_names_no_unit", "unit": "legend", "waits_on": "gauge"},
    } in problems(cli, brief)


def test_two_workers_owning_one_file_in_one_wave_are_reported(cli, plans, brief: Path) -> None:
    cli.ok("record set", {"id": "palette", "owns": ["src/meter/render.tsx#colours"]}, runbook=brief)
    plans.unit(brief, "frame", ["src/meter/render.tsx#layout"])
    plans.worker(brief, "frame-worker", ["frame"])
    assert {
        "code": "wave_paths_overlap",
        "wave": 1,
        "workers": ["frame-worker", "meter-worker"],
        "path": "src/meter/render.tsx",
    } in problems(cli, brief)


def test_a_wave_of_several_workers_without_isolation_is_reported(cli, plans, brief: Path) -> None:
    plans.unit(brief, "frame", ["src/meter/frame.ts"])
    plans.worker(brief, "frame-worker", ["frame"])
    assert {"code": "isolation_unnamed", "wave": 1, "workers": 2} in problems(cli, brief)


def test_a_later_leaf_waiting_on_another_workers_leaf_is_reported(cli, plans, brief: Path) -> None:
    plans.unit(brief, "tokens", ["src/meter/tokens.ts"])
    plans.worker(brief, "token-worker", ["tokens"])
    cli.ok(
        "record set",
        {"id": "legend", "waits": [{"unit": "tokens", "needs": "the token type"}]},
        runbook=brief,
    )
    assert {
        "code": "worker_waits_on_other",
        "worker": "meter-worker",
        "unit": "legend",
        "waits_on": "tokens",
    } in problems(cli, brief)


def test_a_brief_unit_holding_units_needs_makes_true_and_its_leaves_the_rest(
    cli, plans, brief: Path
) -> None:
    cli.ok(
        "record add",
        {"kind": "unit", "name": "theme", "changes": "x", "owns": ["src/meter/theme.ts"]},
        runbook=brief,
    )
    plans.unit(brief, "tint", ["src/meter/theme.ts"], parent="theme")
    plans.worker(brief, "meter-worker", ["palette", "legend", "theme"])
    found = [p for p in problems(cli, brief) if p["code"] == "record_field_missing"]
    assert found == [{"code": "record_field_missing", "id": "theme", "field": "makes_true"}]
