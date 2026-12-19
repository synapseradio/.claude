"""Tests for the `waves` command.

The parity cases hold the output `plan-waves.py` printed for each readiness file
below, captured before the script was removed. Run with
`make test ARGS=features/plugins/runbook/tests/test_waves.py`.
"""

import json
from pathlib import Path

import pytest
from conftest import first_line

CLEAN = """\
# readiness

- pass: gather
- contract: api | open | the api between a and b
- contract: fmt | fixed | the format
- unit: base | the base | owns: src/base.py, README.md | provides: api | consumes: fmt | waits: none
- unit: user | the user | owns: src/user.py, README.md | provides: | consumes: api | waits: none
- unit: docs | the docs | owns: README.md#usage | provides: | consumes: | waits: user (the code it needs)
- unit: solo | alone | owns: src/solo.py | provides: | consumes: | waits: none
"""
BAD = """\
- contract: api | maybe | x
- unit: a | one | owns: x.py#f, y.py | provides: api | consumes: | waits: ghost (nothing)
- unit: b | two | owns: x.py | provides: nope | consumes: | waits: none
- unit: a | again | owns: z.py | provides: | consumes: | waits: none
"""
CYCLE = """\
- unit: a | one | owns: a.py | provides: | consumes: | waits: b (b code)
- unit: b | two | owns: b.py | provides: | consumes: | waits: a (a code)
"""
COLLIDE = """\
- unit: a | one | owns: x.py#f | provides: | consumes: | waits: none
- unit: b | two | owns: x.py | provides: | consumes: | waits: none
- unit: c | three | owns: x.py#g | provides: | consumes: | waits: none
"""
OVERLAP = (
    "{} and {} both own x.py and neither waits on the other:"
    " name each unit's region, or give the path to one unit"
)

# (readiness text, exit code, waves, widest, longest, open_contracts, hotspots, problems)
PARITY = {
    "clean": (
        CLEAN,
        0,
        [["base", "solo"], ["user"], ["docs"]],
        2,
        3,
        [{"name": "api", "frees": ["docs", "user"]}],
        [{"path": "README.md", "units": ["base", "user", "docs"]}],
        [],
    ),
    "bad": (
        BAD,
        1,
        [],
        0,
        0,
        [],
        [],
        [
            "contract api is marked maybe, neither fixed nor open",
            "two unit lines are named a",
            "b provides nope, which no contract line names",
        ],
    ),
    "cycle": (CYCLE, 1, [], 0, 0, [], [], ["a and b wait on each other in a cycle"]),
    "collide": (
        COLLIDE,
        1,
        [["a", "b", "c"]],
        3,
        1,
        [],
        [],
        [OVERLAP.format("a", "b"), OVERLAP.format("b", "c")],
    ),
}


def unit(name: str, owns: list[str], waits: list[str] | None = None) -> dict:
    return {
        "kind": "unit",
        "id": name,
        "changes": f"changes {name}",
        "owns": owns,
        "provides": [],
        "consumes": [],
        "waits": [{"unit": other, "needs": "its code"} for other in waits or []],
    }


def set_readiness(runbook: Path, *records: dict, subplans: list[dict] | None = None) -> None:
    state = json.loads((runbook / "state.json").read_text())
    state["readiness"] = list(records)
    state["subplans"] = subplans or []
    (runbook / "state.json").write_text(json.dumps(state))


@pytest.mark.parametrize("name", PARITY)
def test_readiness_file_prints_what_plan_waves_printed(cli, tmp_path, name) -> None:
    text, code, waves, widest, longest, open_contracts, hotspots, problems = PARITY[name]
    readiness = tmp_path / f"{name}.md"
    readiness.write_text(text)

    result = cli("waves", "--readiness", str(readiness))

    assert result.returncode == code, result.stderr
    assert first_line(result.stdout) == {
        "ok": code == 0,
        "waves": waves,
        "widest": widest,
        "longest": longest,
        "open_contracts": open_contracts,
        "hotspots": hotspots,
        "problems": problems,
    }


def test_readiness_file_without_a_unit_exits_2(cli, tmp_path) -> None:
    readiness = tmp_path / "empty.md"
    readiness.write_text("- contract: api | fixed | x\n")

    result = cli("waves", "--readiness", str(readiness))

    assert result.returncode == 2
    assert "unit" in result.stderr


def test_waves_needs_one_source(cli) -> None:
    assert cli("waves").returncode == 2


def test_run_book_records_give_the_same_waves_and_are_stored(cli, runbook_dir) -> None:
    set_readiness(
        runbook_dir,
        {"kind": "contract", "id": "api", "status": "open", "boundary": "the api"},
        {**unit("base", ["src/base.py"]), "provides": ["api"]},
        {**unit("user", ["src/user.py"]), "consumes": ["api"]},
        unit("docs", ["docs/a.md"], waits=["user"]),
    )

    result = cli("waves", "--runbook", str(runbook_dir))

    assert result.returncode == 0, result.stderr
    printed = first_line(result.stdout)
    assert printed["waves"] == [["base"], ["user"], ["docs"]]
    assert printed["open_contracts"] == [{"name": "api", "frees": ["docs", "user"]}]
    stored = json.loads((runbook_dir / "state.json").read_text())["waves"]
    assert {key: stored[key] for key in printed} == printed
    assert len(stored["units_sha256"]) == 64


def test_two_units_owning_one_region_without_waiting_exit_1_naming_both(cli, runbook_dir) -> None:
    set_readiness(runbook_dir, unit("left", ["a.py#f"]), unit("right", ["a.py"]))

    result = cli("waves", "--runbook", str(runbook_dir))

    assert result.returncode == 1
    problems = first_line(result.stdout)["problems"]
    assert len(problems) == 1
    assert "left" in problems[0]
    assert "right" in problems[0]
    assert "a.py" in problems[0]


def test_a_unit_that_stands_for_a_subplan_is_placed_like_any_unit(cli, runbook_dir) -> None:
    set_readiness(
        runbook_dir,
        unit("child", ["sub/"]),
        unit("after", ["x.py"], waits=["child"]),
        subplans=[{"name": "child", "runbook": "/x/child.runbook", "status": "out"}],
    )

    result = cli("waves", "--runbook", str(runbook_dir))

    assert result.returncode == 0, result.stderr
    assert first_line(result.stdout)["waves"] == [["child"], ["after"]]


def test_run_book_without_a_unit_exits_2(cli, runbook_dir) -> None:
    result = cli("waves", "--runbook", str(runbook_dir))

    assert result.returncode == 2


def test_run_book_without_state_exits_4(cli, tmp_path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()

    result = cli("waves", "--runbook", str(empty))

    assert result.returncode == 4
