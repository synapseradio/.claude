"""Tests for the prep-plan skill's `scripts/runbook.py`.

Run with `make test ARGS=features/plugins/prep/tests`.

Every test runs a copy of the script beside fixture templates that follow the
template-fences contract, so the tests hold while the real files under
`assets/` are rewritten. Each program starts from an empty environment holding
a home directory inside the suite's sandbox, and the sandbox is removed when
the run ends. The script itself runs under the interpreter that runs pytest,
whose version may differ from the one the skill requests through uv.
"""

import ast
import hashlib
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = PLUGIN_ROOT / "skills/prep-plan/scripts/runbook.py"
FLOOR = (3, 14)
SANDBOX_PREFIX = "prep-runbook-tests-"

LEAN_FIXTURE = """# Lean plan template (fixture)

Text before the fence belongs to no template.

````markdown
# [title]

Goal: [one line]

```text
a three-backtick block inside the template
```

- last line
````

Text after the fence belongs to no template.
"""
LEAN_PLAN = (
    "# [title]\n\nGoal: [one line]\n\n```text\na three-backtick block inside the template\n```\n\n"
    "- last line\n"
)
BRIEF_FIXTURE = "Intro.\n\n````markdown\n# [brief title]\n\n- brief body\n````\n"
BRIEF_PLAN = "# [brief title]\n\n- brief body\n"
FILE_FIXTURE = """# Run-book file (fixture)

```markdown
# [reader]: [what it builds]

- reader: [name]
```

The body, which init does not write:

```markdown
- owns: [paths]
```
"""
FILE_HEADER = "# [reader]: [what it builds]\n\n- reader: [name]\n"


def _process_is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _remove_abandoned_sandboxes() -> None:
    for leftover in Path(tempfile.gettempdir()).glob(f"{SANDBOX_PREFIX}*"):
        pid = leftover.name.removeprefix(SANDBOX_PREFIX).split("-")[0]
        if pid.isdigit() and not _process_is_running(int(pid)):
            shutil.rmtree(leftover, ignore_errors=True)


@pytest.fixture(scope="session")
def sandbox_root() -> Iterator[Path]:
    _remove_abandoned_sandboxes()
    root = Path(tempfile.mkdtemp(prefix=f"{SANDBOX_PREFIX}{os.getpid()}-")).resolve()
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


class World:
    """One test's directory, with a skill directory holding the script and fixture templates."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.home = root / "home"
        self.data = root / "data"
        self.work = root / "work"
        for directory in (self.home, self.data, self.work):
            directory.mkdir()
        self.skill = root / "skill"
        (self.skill / "scripts").mkdir(parents=True)
        (self.skill / "assets").mkdir()
        shutil.copy(SCRIPT, self.skill / "scripts/runbook.py")
        (self.skill / "assets/plan-lean.md").write_text(LEAN_FIXTURE)
        (self.skill / "assets/plan-brief.md").write_text(BRIEF_FIXTURE)
        (self.skill / "assets/run-book-file.md").write_text(FILE_FIXTURE)

    @property
    def env(self) -> dict[str, str]:
        git_dir = Path(shutil.which("git") or "/usr/bin/git").parent
        return {
            "HOME": str(self.home),
            "PATH": f"{git_dir}:/usr/bin:/bin",
            "TMPDIR": str(self.root),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }

    def git(self, cwd: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(cwd), *args], env=self.env, check=True, capture_output=True
        )

    def runbook(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-I", str(self.skill / "scripts/runbook.py"), *args],
            env=self.env,
            cwd=cwd or self.work,
            capture_output=True,
            text=True,
            check=False,
        )

    def init(
        self, home: str, *extra: str, plan: str = "my-plan", cwd: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        return self.runbook(
            "init", "--home", home, "--data", str(self.data), "--plan-name", plan,
            *(["--cwd", str(cwd)] if cwd else []), *extra,
        )  # fmt: skip


@pytest.fixture
def world(sandbox_root: Path) -> World:
    directory = sandbox_root / f"t{next(_counter)}"
    directory.mkdir()
    return World(directory)


_counter = itertools.count()


def parsed(result: subprocess.CompletedProcess[str]) -> dict:
    assert result.returncode in (0, 1), result.stderr
    return json.loads(result.stdout)


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def test_init_creates_the_layout_at_the_default_home_and_reports_it(world: World) -> None:
    result = world.init("", "--form", "lean", "--file", "lane-one.md")

    assert result.returncode == 0, result.stderr
    runbook = world.data / "runbooks" / world.work.name / "my-plan.runbook"
    report = json.loads(result.stdout)
    assert report["runbook"] == str(runbook)
    assert report["plan"] == str(runbook / "plan.md")
    assert report["artifacts"] == str(runbook / "artifacts")
    assert report["logs"] == str(runbook / "logs")
    assert (runbook / "artifacts").is_dir()
    assert (runbook / "logs").is_dir()
    assert (runbook / "plan.md").read_text() == LEAN_PLAN
    assert str(runbook / "plan.md") in report["created"]
    assert str(runbook / "lane-one.md") in report["created"]
    assert report["kept"] == []


@pytest.mark.parametrize("home", ["", "   ", "${user_config.runbook_home}"])
def test_an_unset_home_resolves_by_the_default_template(world: World, home: str) -> None:
    report = parsed(world.init(home))

    assert report["runbook"] == str(world.data / "runbooks" / world.work.name / "my-plan.runbook")


def test_data_home_and_plan_tokens_resolve(world: World) -> None:
    by_data = parsed(world.init("{data}/by-data/{plan}"))
    by_home = parsed(world.init("{home}/by-home/{plan}"))
    by_tilde = parsed(world.init("~/by-tilde/{plan}"))

    assert by_data["runbook"] == str(world.data / "by-data/my-plan")
    assert by_home["runbook"] == str(world.home / "by-home/my-plan")
    assert by_tilde["runbook"] == str(world.home / "by-tilde/my-plan")


def test_project_branch_and_repo_follow_the_repository_holding_the_git_directory(
    world: World,
) -> None:
    repository = world.root / ".claude"
    repository.mkdir()
    world.git(repository, "init", "--initial-branch", "trunk")
    inside = repository / "deep" / "folder"
    inside.mkdir(parents=True)

    report = parsed(world.init("{data}/{project}/{branch}/{plan}", cwd=inside))
    in_repo = parsed(world.init("{repo}/.runbooks/{plan}", cwd=inside))

    assert report["runbook"] == f"{world.data}/-claude/trunk/my-plan"
    assert in_repo["runbook"] == f"{repository}/.runbooks/my-plan"


def test_a_linked_worktree_resolves_project_and_repo_to_the_primary_checkout(world: World) -> None:
    primary = world.root / "primary"
    primary.mkdir()
    world.git(primary, "init", "--initial-branch", "trunk")
    world.git(primary, "commit", "--allow-empty", "-m", "first")
    linked = world.root / "linked"
    world.git(primary, "worktree", "add", "-b", "feature", str(linked))

    report = parsed(world.init("{data}/{project}/{branch}/{plan}", cwd=linked))
    repo = parsed(world.init("{repo}/{plan}", cwd=linked))

    assert report["runbook"] == f"{world.data}/primary/feature/my-plan"
    assert repo["runbook"] == f"{primary}/my-plan"


def test_a_segment_whose_token_is_empty_is_dropped(world: World) -> None:
    detached = world.root / "detached"
    detached.mkdir()
    world.git(detached, "init", "--initial-branch", "trunk")
    world.git(detached, "commit", "--allow-empty", "-m", "first")
    world.git(detached, "checkout", "--detach")

    outside = parsed(world.init("{data}/{project}/{branch}/{plan}"))
    on_detached = parsed(world.init("{data}/{project}/{branch}/{plan}", cwd=detached))

    assert outside["runbook"] == f"{world.data}/{world.work.name}/my-plan"
    assert on_detached["runbook"] == f"{world.data}/detached/my-plan"


@pytest.mark.parametrize(
    ("home", "data", "plan", "argument"),
    [
        ("{data}/{nope}/{plan}", None, "my-plan", "--home"),
        ("{data}/{plan}", "", "my-plan", "--data"),
        ("{data}/{plan}", "${CLAUDE_PLUGIN_DATA}", "my-plan", "--data"),
        ("{repo}/{plan}", None, "my-plan", "--home"),
        ("{data}/{plan}", None, "My_Plan", "--plan-name"),
        ("{data}/{plan}", None, "-leading", "--plan-name"),
        ("relative/{plan}", None, "my-plan", "--home"),
    ],
)
def test_a_usage_error_exits_2_with_one_line_naming_the_argument(
    world: World, home: str, data: str | None, plan: str, argument: str
) -> None:
    result = world.runbook(
        "init", "--home", home, "--data", world.data.as_posix() if data is None else data,
        "--plan-name", plan,
    )  # fmt: skip

    assert result.returncode == 2
    assert result.stdout == ""
    lines = result.stderr.splitlines()
    assert len(lines) == 1
    assert argument in lines[0]
    assert list(world.data.iterdir()) == []


def test_init_run_twice_leaves_every_existing_file_as_it_was(world: World) -> None:
    first = parsed(world.init("{data}/rb", "--form", "lean", "--file", "agent-a.md"))
    plan = Path(first["plan"])
    agent = plan.parent / "agent-a.md"
    plan.write_bytes(b"edited by the planner")
    agent.write_bytes(b"edited by the worker")

    second = parsed(world.init("{data}/rb", "--form", "brief", "--file", "agent-a.md"))

    assert plan.read_bytes() == b"edited by the planner"
    assert agent.read_bytes() == b"edited by the worker"
    assert second["created"] == []
    assert {str(plan), str(agent)} <= set(second["kept"])


def test_a_form_writes_plan_md_from_the_four_backtick_block_of_its_template(world: World) -> None:
    lean = parsed(world.init("{data}/lean", "--form", "lean"))
    brief = parsed(world.init("{data}/brief", "--form", "brief"))

    assert Path(lean["plan"]).read_text() == LEAN_PLAN
    assert Path(brief["plan"]).read_text() == BRIEF_PLAN


def test_a_file_is_written_from_the_first_block_of_the_run_book_header_template(
    world: World,
) -> None:
    report = parsed(world.init("{data}/rb", "--file", "lane-one.md", "--file", "unit-two.md"))

    runbook = Path(report["runbook"])
    assert (runbook / "lane-one.md").read_text() == FILE_HEADER
    assert (runbook / "unit-two.md").read_text() == FILE_HEADER
    assert not (runbook / "plan.md").exists()


def test_publish_leaves_the_target_holding_the_bytes_of_plan_md(world: World) -> None:
    runbook = Path(parsed(world.init("{data}/rb"))["runbook"])
    content = b"# Plan\r\n\xff\xfe no final newline  "
    (runbook / "plan.md").write_bytes(content)
    target = world.root / "plan-mode-file.md"
    target.write_bytes(b"older and longer text that publish must replace entirely")

    result = world.runbook("publish", "--runbook", str(runbook), "--to", str(target))

    assert result.returncode == 0, result.stderr
    assert target.read_bytes() == content
    assert json.loads(result.stdout) == {
        "plan": str(runbook / "plan.md"),
        "published": str(target),
        "sha256": digest(content),
        "identical": True,
    }


def test_check_exits_0_on_identical_files_and_1_on_differing_or_missing_ones_and_writes_nothing(
    world: World,
) -> None:
    runbook = Path(parsed(world.init("{data}/rb"))["runbook"])
    (runbook / "plan.md").write_bytes(b"the plan")
    target = world.root / "plan-mode-file.md"
    absent = world.root / "absent.md"

    target.write_bytes(b"the plan")
    same = world.runbook("check", "--runbook", str(runbook), "--to", str(target))
    target.write_bytes(b"the plan, changed")
    differs = world.runbook("check", "--runbook", str(runbook), "--to", str(target))
    missing_target = world.runbook("check", "--runbook", str(runbook), "--to", str(absent))
    (runbook / "plan.md").unlink()
    missing_plan = world.runbook("check", "--runbook", str(runbook), "--to", str(target))

    assert [r.returncode for r in (same, differs, missing_target, missing_plan)] == [0, 1, 1, 1]
    assert json.loads(same.stdout)["identical"] is True
    assert json.loads(same.stdout)["sha256"] == digest(b"the plan")
    for failed in (differs, missing_target, missing_plan):
        assert json.loads(failed.stdout)["identical"] is False
    assert target.read_bytes() == b"the plan, changed"
    assert not absent.exists()
    assert not (runbook / "plan.md").exists()


def test_status_names_the_session_or_the_coordinator_as_the_one_who_works_the_run_book(
    world: World,
) -> None:
    runbook = Path(parsed(world.init("{data}/rb", "--form", "lean"))["runbook"])
    (runbook / "notes.md").write_text("not a worker file")
    alone = world.runbook("status", "--runbook", str(runbook))
    for name in ("unit-b.md", "lane-a.md", "agent-c.md"):
        (runbook / name).write_text("worker")
    (runbook / "artifacts" / "lane-nested.md").write_text("not at the top level")
    with_workers = world.runbook("status", "--runbook", str(runbook))

    assert alone.returncode == with_workers.returncode == 0
    assert json.loads(alone.stdout) == {
        "runbook": str(runbook),
        "plan": str(runbook / "plan.md"),
        "worker_files": [],
        "worked_by": "session",
    }
    listed = json.loads(with_workers.stdout)
    assert listed["worker_files"] == [
        str(runbook / n) for n in ("agent-c.md", "lane-a.md", "unit-b.md")
    ]
    assert listed["worked_by"] == "coordinator"


def test_status_exits_1_where_plan_md_is_missing(world: World) -> None:
    runbook = Path(parsed(world.init("{data}/rb"))["runbook"])

    result = world.runbook("status", "--runbook", str(runbook))

    assert result.returncode == 1
    assert json.loads(result.stdout)["plan"] is None


def test_the_script_parses_at_the_python_floor() -> None:
    ast.parse(SCRIPT.read_text(), filename=str(SCRIPT), feature_version=FLOOR)
