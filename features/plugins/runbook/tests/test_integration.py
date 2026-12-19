"""One run book carried through every command, against the plugin's real assets and waves.

Unlike the per-command tests, nothing here stubs `waves.py` or the templates: the gates that rest
on `lint` and `waves` run for real, and every file of the run book is written through the CLI.
"""

import json
import shutil
from pathlib import Path

import pytest
from conftest import PLUGIN_ROOT, Cli
from test_lint import brief_plan, lean_plan

SKILL = PLUGIN_ROOT / "skills/runbook"

STORY_TEXT = "As a reader, when I click, I want a count, so that I know."


class Session:
    """The planner's and coordinator's view of one run book: every call goes through the CLI."""

    def __init__(self, cli: Cli, runbook: Path) -> None:
        self.cli = cli
        self.runbook = runbook
        self.repo = cli.root / "repo"

    def run(self, *args: str, stdin: str | None = None, code: int = 0) -> dict:
        flag = [] if args[0] in ("init", "show") else ["--runbook", str(self.runbook)]
        command, rest = args[:1], args[1:]
        if args[0] in ("line", "run", "plan", "file"):
            command, rest = args[:2], args[2:]
        result = self.cli(*command, *flag, *rest, stdin=stdin)
        assert result.returncode == code, f"{args}: {result.returncode}\n{result.stderr}"
        return json.loads(result.stdout.splitlines()[0]) if result.stdout else {}

    def line(self, kind: str, *flags: str) -> str:
        return self.run("line", "add", "--kind", kind, *flags)["id"]

    def pass_to(self, target: str, *flags: str, code: int = 0) -> dict:
        return self.run("pass", "--to", target, *flags, code=code)

    @property
    def state(self) -> dict:
        return json.loads((self.runbook / "state.json").read_text())

    def size_lines(self, isolation_answer: str = "worktrees") -> None:
        answers = {"repos": "one repository", "sessions": "one session", "subplans": "one plan"}
        for question, answer in answers.items():
            self.line("size", "--question", question, "--answer", answer, "--fact", "f")
        self.line("size", "--question", "isolation", "--answer", isolation_answer, "--fact", "f")


@pytest.fixture
def real_skill(cli: Cli) -> Cli:
    """Swap the sandbox's fixture assets and references for the plugin's own."""
    for name in ("assets", "references"):
        shutil.rmtree(cli.skill / name)
        shutil.copytree(SKILL / name, cli.skill / name)
    return cli


@pytest.fixture
def session(real_skill: Cli, runbook_dir: Path) -> Session:
    return Session(real_skill, runbook_dir)


def align_and_size(session: Session) -> str:
    intent = session.line("intent", "--text", "The widget counts each click.")
    session.run("line", "set", intent, "--status", "confirmed", "--by", "user: yes, that")
    session.line("story", "--text", STORY_TEXT, "--done-when", "the counter shows 1 after a click")
    session.pass_to("size")
    session.size_lines()
    session.pass_to("gather")
    return intent


def add_units(session: Session, *, b_waits: str | None = None) -> None:
    session.line("unit", "--name", "a", "--changes", "a changes", "--owns", "a.py")
    waits = ["--waits", b_waits] if b_waits else []
    session.line("unit", "--name", "b", "--changes", "b changes", "--owns", "b.py", *waits)


def fill_plan(session: Session) -> None:
    """Replace plan.md and the worker files with filled text; the pass stays at write."""
    session.run("put", "--file", "plan.md", stdin=brief_plan(session.runbook))
    for name in ("a", "b"):
        session.run("file", "new", "--name", f"lane-{name}.md", "--reader", name, "--unit", name)
        body = f"# {name}: builds\n\n- reader: {name}\n\n## Notes\n"
        session.run("put", "--file", f"lane-{name}.md", stdin=body)


def test_one_run_book_goes_from_init_to_run_finish_through_every_command(
    session: Session, tmp_path: Path
) -> None:
    repo = session.repo
    base = session.cli.git(repo, "rev-parse", "HEAD")
    session.cli.git(repo, "commit", "--allow-empty", "-m", "feat: a")
    landed = session.cli.git(repo, "rev-parse", "HEAD")
    published = tmp_path / "plan-mode.md"

    session.run("show", "--list")
    align_and_size(session)
    add_units(session)
    session.run("tools", "--repo", str(repo))
    session.run("waves")
    session.pass_to("settle")
    session.run("plan", "new", "--form", "brief")
    session.run("status")
    assert session.state["planning"]["pass"] == "write"
    fill_plan(session)
    session.run("edit", "--file", "lane-a.md", stdin=_edit("builds", "counts"))
    session.run("read", "--file", "lane-a.md")
    session.pass_to("verify")
    session.pass_to("exit")
    session.run("lint")
    session.run("publish", "--to", str(published))
    session.run("check", "--to", str(published))
    session.run("approve")
    session.run("handover")
    session.run("run", "start")
    for worker in ("a", "b"):
        session.run(
            "log", "--kind", "spawn", "--worker", worker, "--agent-type", "general-purpose",
            "--agent-id", f"id-{worker}", "--model", "sonnet", "--effort", "low",
        )  # fmt: skip
        session.run(
            "log", "--kind", "report", "--worker", worker, "--first-line", f"landed {landed[:7]} x"
        )
        session.run("land", "--worker", worker, "--base", base, "--landed", landed)
    session.run("log", "--kind", "wave-end", "--wave", "1")
    story_id = next(line["id"] for line in session.state["readiness"] if line["kind"] == "story")
    session.run(
        "log", "--kind", "check", "--command", "make test", "--result", "passed",
        "--detail", "ok", "--story", story_id,
    )  # fmt: skip
    session.run("run", "finish")

    final = session.state
    assert final["run"]["state"] == "done"
    assert [land["worker"] for land in final["landings"]] == ["a", "b"]
    assert published.read_bytes() == (session.runbook / "plan.md").read_bytes()


def _edit(old: str, new: str) -> str:
    return f"<<<<<<< old\n{old}\n=======\n{new}\n>>>>>>> new\n"


def test_a_one_unit_subplan_keeps_the_run_line_plan_new_wrote_through_its_return(
    session: Session,
) -> None:
    made = session.cli("init", "--parent", str(session.runbook), "--plan-name", "kid")
    kid = Session(session.cli, Path(json.loads(made.stdout.splitlines()[0])["runbook"]))
    align_and_size(kid)
    kid.line("unit", "--name", "widget", "--changes", "c", "--owns", "widget.py")
    kid.pass_to("settle")
    kid.run("plan", "new")
    lines = (kid.runbook / "plan.md").read_text().splitlines()
    run_line = next(line for line in lines if line.startswith("Run:"))

    kid.run("put", "--file", "plan.md", stdin=lean_plan(kid.runbook, run_line))
    kid.pass_to("verify")
    kid.pass_to("exit")
    kid.run("return")

    assert str(session.runbook / "plan.md") in run_line
    assert session.state["subplans"][0]["status"] == "returned"


def test_settle_is_refused_while_waves_reports_a_problem(session: Session) -> None:
    align_and_size(session)
    session.line("unit", "--name", "a", "--changes", "c", "--owns", "a.py", "--waits", "b: code")
    session.line("unit", "--name", "b", "--changes", "c", "--owns", "b.py", "--waits", "a: code")

    assert session.run("waves", code=1)["problems"]
    refusal = session.pass_to("settle", code=1)

    assert refusal["refused"] is True
    assert any(item.startswith("waves:") for item in refusal["unmet"])
    assert session.state["planning"]["pass"] == "gather"


def test_leaving_write_and_verify_is_refused_while_lint_reports_a_problem(
    session: Session,
) -> None:
    align_and_size(session)
    add_units(session)
    session.pass_to("settle")
    session.run("plan", "new")

    from_write = session.pass_to("verify", code=1)
    assert any(item.startswith("lint check") for item in from_write["unmet"])
    assert session.state["planning"]["pass"] == "write"

    fill_plan(session)
    session.pass_to("verify")
    plan = brief_plan(session.runbook).replace("## Invitations", "## Other")
    session.run("put", "--file", "plan.md", stdin=plan)
    from_verify = session.pass_to("exit", code=1)
    assert any(item.startswith("lint check") for item in from_verify["unmet"])
    assert session.state["planning"]["pass"] == "verify"


def test_lint_reports_wave_headings_that_disagree_with_the_real_waves(session: Session) -> None:
    align_and_size(session)
    add_units(session, b_waits="a: code")
    session.pass_to("settle")
    session.run("plan", "new")
    fill_plan(session)

    report = session.run("lint", code=1)

    assert {problem["check"] for problem in report["problems"]} == {10}


def test_next_prints_the_references_each_pass_routes_by_the_size_answers(
    session: Session,
) -> None:
    align_and_size(session)
    add_units(session)
    session.pass_to("settle")
    session.run("plan", "new")

    at_write = session.cli("next", "--runbook", str(session.runbook))
    fill_plan(session)
    session.pass_to("verify")
    at_verify = session.cli("next", "--runbook", str(session.runbook))

    write_names = [entry["name"] for entry in json.loads(at_write.stdout.splitlines()[0])["read"]]
    verify_names = [entry["name"] for entry in json.loads(at_verify.stdout.splitlines()[0])["read"]]
    assert {"plan-lines", "example-coordinated-plan"} <= set(write_names)
    assert {"several-units", "workers"} <= set(verify_names)
    assert "several-repositories" not in write_names + verify_names


def test_a_size_answer_other_than_the_single_case_routes_its_reference(session: Session) -> None:
    intent = session.line("intent", "--text", "t")
    for question, answer in (
        ("repos", "two repositories"),
        ("sessions", "one session"),
        ("subplans", "one plan"),
    ):
        session.line("size", "--question", question, "--answer", answer, "--fact", "f")
    session.run("line", "set", intent, "--status", "confirmed", "--by", "user: yes")
    session.line("story", "--text", STORY_TEXT, "--done-when", "d")
    session.pass_to("size")

    routed = session.run("next", "--names-only")["read"]

    assert [entry["name"] for entry in routed] == ["several-repositories"]


def test_a_plan_with_crlf_endings_and_a_non_utf8_byte_publishes_byte_for_byte(
    session: Session, tmp_path: Path
) -> None:
    align_and_size(session)
    session.line("unit", "--name", "widget", "--changes", "c", "--owns", "widget.py")
    session.pass_to("settle")
    session.run("plan", "new")
    plan = lean_plan(session.runbook).replace("\n", "\r\n").encode() + b"\xff\r\n"
    source = tmp_path / "plan-source.md"
    source.write_bytes(plan)
    session.run("put", "--file", "plan.md", "--from", str(source))
    session.pass_to("verify")
    session.pass_to("exit")
    target = tmp_path / "plan-mode.md"

    session.run("publish", "--to", str(target))

    assert target.read_bytes() == plan
