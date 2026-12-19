"""Fixtures for the runbook plugin's tests.

`cli` runs a copy of the skill's `scripts/` beside fixture assets and references
that follow the template-fences contract, so the tests hold while the real
files are rewritten. Each run starts from an empty environment whose home
directory sits inside the test's `tmp_path`. The script runs under the
interpreter that runs pytest.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = PLUGIN_ROOT / "skills/runbook/scripts"

FIXTURE_ASSETS = {
    "plan-lean.md": "# Lean plan (fixture)\n\n````markdown\n# [title]\n\nGoal: [one line]\n````\n",
    "plan-brief.md": "# Brief plan (fixture)\n\n````markdown\n# [title]\n\n- brief body\n````\n",
    "run-book-file.md": "# Run-book file (fixture)\n\n```markdown\n# [reader]\n\n- reader: [name]\n```\n",
}
FIXTURE_REFERENCES = {
    "workers.md": "# Workers (fixture)\n\n## Gather\n\nGather text.\n",
}


class Sandbox:
    """A test's directory: `home` and `data` under `root`, a copy of the CLI under `skill`, and git."""

    def __init__(self, root: Path, scripts: Path) -> None:
        self.root = root
        self.home = root / "home"
        self.data = root / "data"
        self.skill = root / "skill"
        for directory in (self.home, self.data):
            directory.mkdir(parents=True)
        shutil.copytree(scripts, self.skill / "scripts")
        self.git_dir = Path(shutil.which("git") or "/usr/bin/git").parent

    @property
    def env(self) -> dict[str, str]:
        return {
            "HOME": str(self.home),
            "PATH": f"{self.git_dir}:/usr/bin:/bin",
            "TMPDIR": str(self.root),
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }

    def git(self, cwd: Path, *args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(cwd), *args], env=self.env, check=True, capture_output=True, text=True
        ).stdout.strip()

    def repository(self, name: str = "repo") -> Path:
        """Make a git repository on branch `trunk` holding one empty commit."""
        path = self.root / name
        path.mkdir()
        self.git(path, "init", "--initial-branch", "trunk")
        self.git(path, "commit", "--allow-empty", "-m", "first")
        return path


class Cli(Sandbox):
    """Runs the copied CLI beside fixture assets and references."""

    def __init__(self, root: Path, scripts: Path) -> None:
        super().__init__(root, scripts)
        for directory in (self.skill / "assets", self.skill / "references"):
            directory.mkdir()
        for name, text in FIXTURE_ASSETS.items():
            (self.skill / "assets" / name).write_text(text)
        for name, text in FIXTURE_REFERENCES.items():
            (self.skill / "references" / name).write_text(text)

    def __call__(
        self, *args: str, stdin: str | None = None, cwd: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-I", str(self.skill / "scripts/runbook.py"), *args],
            env=self.env,
            cwd=cwd or self.root,
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
        )


def state_of(runbook: Path) -> dict:
    return json.loads((runbook / "state.json").read_text())


def set_state(runbook: Path, **changes: object) -> None:
    state = state_of(runbook)
    state.update(changes)
    (runbook / "state.json").write_text(json.dumps(state))


def first_line(output: subprocess.CompletedProcess[str] | str) -> dict:
    """The JSON object on line 1 of a command's stdout, given the result or its stdout."""
    return json.loads(getattr(output, "stdout", output).splitlines()[0])


def ran(cli: Cli, *args: str, code: int = 0) -> dict:
    result = cli(*args)
    assert result.returncode == code, result.stderr
    return first_line(result) if code in (0, 1) else {}


@pytest.fixture(scope="session")
def scripts_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of the skill's `scripts/` with its bytecode compiled, for each sandbox to copy."""
    template = tmp_path_factory.mktemp("runbook-scripts") / "scripts"
    shutil.copytree(SCRIPTS, template, ignore=shutil.ignore_patterns("__pycache__", "tests"))
    subprocess.run([sys.executable, "-I", "-m", "compileall", "-q", str(template)], check=True)
    return template


@pytest.fixture
def cli(tmp_path: Path, scripts_template: Path) -> Cli:
    return Cli(tmp_path / "cli", scripts_template)


@pytest.fixture
def runbook_dir(cli: Cli) -> Path:
    repo = cli.repository()
    result = cli(
        "init",
        "--plan-name",
        "x",
        "--home",
        "{data}/rb",
        "--data",
        str(cli.data),
        "--cwd",
        str(repo),
    )
    assert result.returncode == 0, result.stderr
    return cli.data / "rb"
