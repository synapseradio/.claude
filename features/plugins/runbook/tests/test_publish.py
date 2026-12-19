"""`runbook publish`, `approve`, and `return` move a linted plan out of planning."""

import hashlib
import json
from pathlib import Path

import pytest
from conftest import Cli
from test_lint import Book, filled_lean, lean_plan, sandbox_book, story, unit


def at_exit(book: Book) -> Book:
    book.set_state(
        planning={"stage": "planning", "pass": "exit", "waits": {"on": "nothing"}, "since": "t"}
    )
    return book


@pytest.fixture
def lean(cli: Cli, runbook_dir: Path) -> Book:
    return filled_lean(sandbox_book(cli, runbook_dir))


@pytest.fixture
def ready(lean: Book) -> Book:
    return at_exit(lean)


def subplan_run(parent: Path) -> str:
    return (
        f"Run: the agent running `{parent / 'plan.md'}` starts you on this plan and you report "
        'to it. From the next line on, "you" is the one agent that works this plan.'
    )


def publish(book: Book, target: Path) -> tuple[int, dict]:
    return book.run("publish", "--to", str(target))


def test_publish_on_a_plan_failing_lint_exits_1_and_creates_no_target(ready: Book) -> None:
    ready.write("plan.md", lean_plan(ready.path).replace("## Boundaries", "## Limits"))
    target = ready.cli.root / "plan-mode.md"
    before = (ready.path / "state.json").read_bytes()

    code, report = publish(ready, target)

    assert code == 1
    assert report["lint"]["ok"] is False
    assert not target.exists()
    assert (ready.path / "state.json").read_bytes() == before


def test_publish_before_the_exit_pass_exits_1_and_creates_no_target(lean: Book) -> None:
    target = lean.cli.root / "plan-mode.md"

    code, _ = publish(lean, target)

    assert code == 1
    assert not target.exists()


def test_publish_copies_plan_md_and_records_its_digest(ready: Book) -> None:
    target = ready.cli.root / "plan-mode.md"
    content = (ready.path / "plan.md").read_bytes()

    code, report = publish(ready, target)
    _, status = ready.run("status")

    assert code == 0
    assert target.read_bytes() == content
    assert report["sha256"] == hashlib.sha256(content).hexdigest()
    assert (status["stage"], status["published_current"]) == ("published", True)


def test_approve_records_the_published_plan_and_who_works_it(ready: Book) -> None:
    publish(ready, ready.cli.root / "plan-mode.md")

    code, report = ready.run("approve")

    assert code == 0
    assert report["stage"] == "approved"
    assert ready.state["run"] == {"state": "not_started", "by": "session"}


@pytest.mark.parametrize("published", [True, False])
def test_approve_refuses_a_plan_unpublished_or_changed_since(ready: Book, published: bool) -> None:
    if published:
        publish(ready, ready.cli.root / "plan-mode.md")
        ready.write("plan.md", lean_plan(ready.path) + "\nA late line.\n")
    before = (ready.path / "state.json").read_bytes()

    code, report = ready.run("approve")

    assert code == 1
    assert report["refused"] is True
    assert (ready.path / "state.json").read_bytes() == before


def test_return_hands_a_subplan_back_with_its_goal_and_contracts(lean: Book) -> None:
    made = lean.cli("init", "--parent", str(lean.path), "--plan-name", "sub")
    child = Book(lean.cli, Path(json.loads(made.stdout)["runbook"]))
    child.set_state(readiness=[unit("piece", ["piece.py"]), story(1)])
    child.write("plan.md", lean_plan(child.path, subplan_run(lean.path)))
    at_exit(child)

    code, report = child.run("return")

    entry = lean.state["subplans"][0]
    assert code == 0, report
    assert entry["status"] == "returned"
    assert entry["goal"] == report["goal"] == "The widget counts each click."
    assert child.state["planning"]["stage"] == "handed_back"


def test_return_refuses_a_run_book_without_a_parent(ready: Book) -> None:
    code, report = ready.run("return")

    assert code == 1
    assert report["refused"] is True


def test_check_at_exit_on_an_identical_linted_copy_records_the_publication(ready: Book) -> None:
    target = ready.cli.root / "plan-mode.md"
    target.write_bytes((ready.path / "plan.md").read_bytes())

    code, report = ready.run("check", "--to", str(target))

    assert (code, report["recorded"]) == (0, True)
    assert ready.state["planning"]["stage"] == "published"


def test_check_before_the_exit_pass_writes_nothing(lean: Book) -> None:
    target = lean.cli.root / "plan-mode.md"
    target.write_bytes((lean.path / "plan.md").read_bytes())
    before = (lean.path / "state.json").read_bytes()

    code, report = lean.run("check", "--to", str(target))

    assert (code, report["recorded"]) == (0, False)
    assert (lean.path / "state.json").read_bytes() == before
