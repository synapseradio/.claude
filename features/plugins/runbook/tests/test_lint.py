"""`runbook lint` holds a plan and its worker files to the templates and the state records."""

import json
import shutil
from pathlib import Path

import pytest
from conftest import PLUGIN_ROOT, Cli

ASSETS = PLUGIN_ROOT / "skills/runbook/assets"

SESSION_RUN = (
    "Run: you work this plan yourself, from this text alone, and start no coordinator. You may be "
    "a fresh session holding none of the conversation that planned it; everything the work needs "
    "is below or in a file named below."
)


class Book:
    """A run book in the cli sandbox, whose state the test sets directly."""

    def __init__(self, cli: Cli, path: Path) -> None:
        self.cli = cli
        self.path = path

    @property
    def state(self) -> dict:
        return json.loads((self.path / "state.json").read_text())

    def set_state(self, **changes: object) -> None:
        (self.path / "state.json").write_text(json.dumps(self.state | changes, indent=2))

    def write(self, name: str, text: str) -> None:
        (self.path / name).write_text(text)

    def run(self, command: str, *extra: str) -> tuple[int, dict]:
        result = self.cli(command, "--runbook", str(self.path), *extra)
        assert result.returncode in (0, 1), result.stderr
        return result.returncode, json.loads(result.stdout.splitlines()[0])

    def lint(self) -> tuple[int, dict]:
        return self.run("lint")


def unit(name: str, owns: list[str], waits: tuple[str, ...] = ()) -> dict:
    return {
        "kind": "unit", "id": name, "changes": f"{name} changes", "owns": owns,
        "provides": [], "consumes": [], "waits": [{"unit": w, "needs": "code"} for w in waits],
    }  # fmt: skip


def story(n: int) -> dict:
    return {"kind": "story", "id": f"story-{n}", "text": "a story", "done_when": "it shows"}


def isolation(answer: str) -> dict:
    return {"kind": "size", "id": "size-1", "question": "isolation", "answer": answer, "fact": "f"}


def lean_plan(runbook: Path, run_line: str = SESSION_RUN) -> str:
    return f"""# The widget counts clicks

Goal: The widget counts each click.

{run_line}

## Glossary

- root: /work/repo
- run book: {runbook}. It holds this plan.

## Target outcomes

- As a reader, when I click, I want a count, so that I know.
  - Done when: the counter shows 1 after one click

## Boundaries

None: read widget.py.

## Work

| path | symbol | change |
| --- | --- | --- |
| widget.py | count | add one per click |

## Constraints

Nothing else changes.

## Verification

- the counter test passes
- the suite passes
"""


def coordinator_run(runbook: Path) -> str:
    return (
        "Run: you hold this plan as approved, at the session's top level. Run `runbook handover "
        f"--runbook {runbook}` and read what it prints: a summary of the plan's records, each "
        "design note in full, and the path of every other file in the run book. Open a worker's "
        "file or a subplan only when a question names it. Then, before any edit, start "
        "`work-coordinator` once, in the background, on model `sonnet` at effort `medium`, with "
        "a prompt holding the run book's absolute path, the absolute path of `plan.md` in it, "
        "this plan's Goal line, the Glossary lines for the terms that line uses, and the "
        "Glossary's `runbook` line. Then answer each message it sends, by message, and change "
        'no file this plan covers. From the next line on, "you" is that coordinator.'
    )


def brief_plan(runbook: Path) -> str:
    return f"""# Two lanes build the widget

Goal: The widget counts and shows clicks.

{coordinator_run(runbook)}

Shape: two units in one wave, worked by a coordinator.

## Glossary

- run book: {runbook}. It holds this plan.

## Target outcomes

- As a reader, when I click, I want a count, so that I know.
  - Done when: the counter shows 1 after one click

## Perspective

You coordinate.

## Task

Build the widget.

## Contracts

None: read widget.py.

## Coordination

### Roster

| agent | role | work | type, model, effort | owns | starts in | reports to | run-book file |
| --- | --- | --- | --- | --- | --- | --- | --- |
| you | coordinator | runs this plan | work-coordinator, sonnet, medium | this plan | wave 1 | the advisor | none |
| a | worker | counts | general-purpose, sonnet, low | lane a | wave 1 | you | {runbook / "lane-a.md"} |
| b | worker | shows | general-purpose, sonnet, low | lane b | wave 1 | you | {runbook / "lane-b.md"} |

## Work

### Lane a (wave 1)

- run-book file: {runbook / "lane-a.md"}

### Lane b (wave 1)

- run-book file: {runbook / "lane-b.md"}

## Tooling

- `make test` passes, run on 2026-12-18

## Constraints

Nothing else changes.

## Invitations

Settle the names.

## Verification

- the counter test passes
"""


def sandbox_book(cli: Cli, runbook_dir: Path) -> Book:
    """A run book whose CLI copy reads the plugin's real assets."""
    for asset in ASSETS.glob("*.md"):
        shutil.copy(asset, cli.skill / "assets" / asset.name)
    return Book(cli, runbook_dir)


def filled_lean(book: Book) -> Book:
    book.set_state(readiness=[unit("widget", ["widget.py"]), story(1)])
    book.write("plan.md", lean_plan(book.path))
    return book


@pytest.fixture
def book(cli: Cli, runbook_dir: Path) -> Book:
    return sandbox_book(cli, runbook_dir)


@pytest.fixture
def lean(book: Book) -> Book:
    return filled_lean(book)


@pytest.fixture
def brief(book: Book) -> Book:
    book.set_state(
        readiness=[unit("a", ["a.py"]), unit("b", ["b.py"]), story(1), isolation("worktrees")],
        files=[
            {"name": "lane-a.md", "kind": "lane", "reader": "a", "units": ["a"]},
            {"name": "lane-b.md", "kind": "lane", "reader": "b", "units": ["b"]},
        ],
    )
    book.write("plan.md", brief_plan(book.path))
    for name in ("a", "b"):
        book.write(f"lane-{name}.md", f"# {name}: builds\n\n- reader: {name}\n\n## Notes\n")
    return book


def checks(report: dict) -> set[int]:
    return {problem["check"] for problem in report["problems"]}


@pytest.mark.parametrize("form", ["lean", "brief"])
def test_a_plan_filled_from_its_template_and_matching_state_passes(
    request: pytest.FixtureRequest, form: str
) -> None:
    code, report = request.getfixturevalue(form).lint()

    assert (code, report["problems"], report["form"]) == (0, [], form)


@pytest.mark.parametrize(
    ("old", "new", "check"),
    [
        ("## Boundaries", "## Limits", 1),
        ("None: read widget.py.", "[contract name], in `[path]`", 2),
        ("/rb. It holds", "/other. It holds", 3),
        ("Run: you work this plan yourself", "Run: you hold this plan as approved", 4),
        ("  - Done when: the counter shows 1 after one click\n", "", 5),
        ("- the counter test passes\n- the suite passes\n", "", 6),
    ],
)
def test_each_lean_defect_is_reported_by_its_check(
    lean: Book, old: str, new: str, check: int
) -> None:
    plan = lean_plan(lean.path)
    assert old in plan
    lean.write("plan.md", plan.replace(old, new, 1))

    code, report = lean.lint()

    assert code == 1
    assert check in checks(report)


def test_a_placeholder_is_reported_at_its_file_and_line(lean: Book) -> None:
    plan = lean_plan(lean.path).replace(
        "- root: /work/repo",
        "- root: [the absolute path every relative path below resolves against]",
        1,
    )
    lean.write("plan.md", plan)
    line = (
        plan.splitlines().index(
            "- root: [the absolute path every relative path below resolves against]"
        )
        + 1
    )

    _, report = lean.lint()

    assert [(p["runbook"], p["file"], p["line"], p["check"]) for p in report["problems"]] == [
        (str(lean.path), "plan.md", line, 2)
    ]


def test_a_fresh_brief_template_reports_its_placeholders(book: Book) -> None:
    book.set_state(readiness=[unit("a", ["a.py"]), unit("b", ["b.py"])])
    template = (ASSETS / "plan-brief.md").read_text().split("````markdown\n")[1].split("````")[0]
    book.write("plan.md", template)

    code, report = book.lint()

    assert code == 1
    assert 2 in checks(report)


@pytest.mark.parametrize(
    "part", ["## Task", "## Tooling", "## Invitations", "## Verification", "## Coordination"]
)
def test_a_coordinated_plan_missing_a_required_part_is_reported(brief: Book, part: str) -> None:
    brief.write("plan.md", brief_plan(brief.path).replace(part, "## Other", 1))

    _, report = brief.lint()

    assert any(p["check"] == 1 and part in p["message"] for p in report["problems"])


def test_an_undated_tooling_bullet_and_a_worker_file_without_notes_are_reported(
    brief: Book,
) -> None:
    brief.write("plan.md", brief_plan(brief.path).replace("run on 2026-12-18", "run today"))
    brief.write("lane-b.md", "# b: builds\n\n- reader: b\n")

    _, report = brief.lint()

    assert checks(report) == {7, 8}


def test_a_unit_in_no_worker_file_is_reported(brief: Book) -> None:
    brief.set_state(files=brief.state["files"][:1])

    _, report = brief.lint()

    assert any(p["check"] == 8 and "unit b" in p["message"] for p in report["problems"])


def test_a_worker_or_subplan_the_roster_does_not_name_is_reported(brief: Book) -> None:
    files = brief.state["files"]
    files[1]["reader"] = "someone-else"
    made = brief.cli("init", "--parent", str(brief.path), "--plan-name", "sub")
    assert made.returncode == 0, made.stderr
    brief.set_state(files=files)

    _, report = brief.run("lint", "--no-recurse")

    roster = [p["message"] for p in report["problems"] if "no Roster row" in p["message"]]
    assert len(roster) == 2
    assert any("someone-else" in message for message in roster)
    assert any("subplan sub" in message for message in roster)


def test_two_workers_of_one_wave_owning_one_path_are_reported_by_both_names(brief: Book) -> None:
    readiness = brief.state["readiness"]
    readiness[0]["owns"] = ["a.py#f"]
    readiness[1]["owns"] = ["a.py"]
    brief.set_state(readiness=readiness)

    _, report = brief.lint()

    overlaps = [p["message"] for p in report["problems"] if p["check"] == 11]
    assert len(overlaps) == 1
    assert "lane-a.md" in overlaps[0]
    assert "lane-b.md" in overlaps[0]


def test_a_wave_of_two_workers_needs_an_isolation_mechanism(brief: Book) -> None:
    readiness = brief.state["readiness"]
    readiness[-1] = isolation("one worker at a time")
    brief.set_state(readiness=readiness)

    _, report = brief.lint()

    assert checks(report) == {11}


def test_a_wave_heading_that_disagrees_with_waves_is_reported(brief: Book) -> None:
    readiness = brief.state["readiness"]
    readiness[1] = unit("b", ["b.py"], waits=("a",))
    brief.set_state(readiness=readiness)

    _, report = brief.lint()

    assert checks(report) == {10}


def test_undecided_worked_by_is_reported(lean: Book) -> None:
    lean.set_state(readiness=[story(1)])

    _, report = lean.lint()

    assert any(p["check"] == 4 and "unit" in p["message"] for p in report["problems"])


def test_without_state_lint_checks_the_files_and_names_each_check_it_skips(lean: Book) -> None:
    (lean.path / "state.json").unlink()
    lean.write("plan.md", lean_plan(lean.path).replace("## Boundaries", "## Limits"))

    code, report = lean.lint()

    assert code == 1
    assert checks(report) == {1}
    assert [s["check"] for s in report["skipped"]] == [4, 5, 10, 11]


def test_a_subplan_is_named_with_its_path_and_its_own_problems_surface(lean: Book) -> None:
    made = lean.cli("init", "--parent", str(lean.path), "--plan-name", "sub")
    child = Path(json.loads(made.stdout)["runbook"])
    (child / "plan.md").write_text("# no parts\n")

    _, report = lean.lint()
    _, flat = lean.run("lint", "--no-recurse")

    assert any(p["check"] == 9 and str(child) in p["message"] for p in report["problems"])
    assert any(p["runbook"] == str(child) for p in report["problems"])
    assert all(p["runbook"] == str(lean.path) for p in flat["problems"])


def test_a_unit_standing_for_a_subplan_needs_no_worker_file_and_its_owns_count(
    brief: Book,
) -> None:
    made = brief.cli("init", "--parent", str(brief.path), "--plan-name", "sub")
    child = Path(json.loads(made.stdout)["runbook"])
    (child / "plan.md").write_text("# sub\n")
    brief.set_state(readiness=[*brief.state["readiness"], unit("sub", ["a.py"])])

    _, report = brief.run("lint", "--no-recurse")

    assert not any("unit sub" in p["message"] for p in report["problems"])
    assert any(p["check"] == 11 and "subplan sub" in p["message"] for p in report["problems"])


def test_a_messages_table_beside_the_roster_lints_clean(brief: Book) -> None:
    messages = (
        "### Messages\n\n| event | from | to | holds |\n| --- | --- | --- | --- |\n"
        "| a lane lands | a | you | its SHA |\n\n## Work\n"
    )
    brief.write("plan.md", brief_plan(brief.path).replace("## Work\n", messages, 1))

    code, report = brief.lint()

    assert (code, report["problems"]) == (0, [])
