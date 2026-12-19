"""Fixtures for the runbook plugin's tests.

`cli` runs a copy of the skill's `scripts/` as a process, with JSON on standard
input, from an empty environment whose home directory sits inside the test's
`tmp_path`. The script runs under the interpreter that runs pytest.
"""

import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = PLUGIN_ROOT / "skills/runbook/scripts"


@dataclass(frozen=True)
class Result:
    """One call's exit code, the JSON object of its first line, and every byte it printed."""

    code: int
    stdout: bytes
    stderr: bytes

    @property
    def response(self) -> dict:
        return json.loads(self.stdout.split(b"\n", 1)[0])

    @property
    def text(self) -> bytes:
        """What a read command printed below its first line and the blank line after it."""
        rest = self.stdout.split(b"\n", 1)[1]
        assert rest.startswith(b"\n"), self.stdout
        return rest[1:]


class Cli:
    """A test's directory, `home` and `data` under it, a copy of the script, and git."""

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

    def __call__(
        self,
        command: str,
        data: dict | None = None,
        *,
        runbook: Path | None = None,
        body: str | bytes | None = None,
        stdin: bytes | None = None,
        args: tuple[str, ...] = (),
    ) -> Result:
        """Run `command` with `data` as its JSON object, and `body` below it where given."""
        argv = [*command.split(), *(["--runbook", str(runbook)] if runbook else []), *args]
        if stdin is None and data is not None:
            stdin = json.dumps(data).encode()
            if body is not None:
                stdin += b"\n\n" + (body.encode() if isinstance(body, str) else body)
        result = subprocess.run(
            [sys.executable, "-I", str(self.skill / "scripts/runbook.py"), *argv],
            env=self.env,
            cwd=self.root,
            input=stdin or b"",
            capture_output=True,
            check=False,
        )
        return Result(result.returncode, result.stdout, result.stderr)

    def ok(self, command: str, data: dict | None = None, **kwargs: object) -> dict:
        """Run a call that must succeed, and return its response."""
        result = self(command, data, **kwargs)
        assert result.code == 0, result.stdout
        assert result.stderr == b""
        return result.response

    def open(self, name: str = "usage-meter", directory: Path | None = None) -> Path:
        """Open a run book under `data` for a repository of its own, and return its path."""
        repo = directory or self.repository()
        response = self.ok(
            "open",
            {
                "name": name,
                "directory": str(repo),
                "home_template": "{data}/runbooks/{plan}.runbook",
                "plugin_data": str(self.data),
            },
        )
        return Path(response["runbook"])

    @staticmethod
    def state(runbook: Path) -> dict:
        """The run book's stored JSON."""
        return json.loads((runbook / "state.json").read_text())

    @staticmethod
    def set_state(runbook: Path, **changes: object) -> None:
        """Change top-level keys of `state.json`, for a state no command in reach can make."""
        state = Cli.state(runbook)
        state.update(changes)
        (runbook / "state.json").write_text(json.dumps(state))

    @staticmethod
    def set_stage(runbook: Path, stage: str, **planning: object) -> None:
        """Put the run book in `stage`, with any further planning keys."""
        current = Cli.state(runbook)["planning"]
        Cli.set_state(runbook, planning={**current, "stage": stage, **planning})

    @staticmethod
    def tree(runbook: Path) -> list[str]:
        """Every file and directory in the run book, relative to it, the lock left out."""
        return sorted(
            str(path.relative_to(runbook)) + ("/" if path.is_dir() else "")
            for path in runbook.rglob("*")
            if path.name != ".state.lock"
        )


@pytest.fixture(scope="session")
def scripts_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of the skill's `scripts/` with its bytecode compiled, for each test to copy."""
    template = tmp_path_factory.mktemp("runbook-scripts") / "scripts"
    shutil.copytree(SCRIPTS, template, ignore=shutil.ignore_patterns("__pycache__", "tests"))
    subprocess.run([sys.executable, "-I", "-m", "compileall", "-q", str(template)], check=True)
    return template


@pytest.fixture
def cli(tmp_path: Path, scripts_template: Path) -> Cli:
    return Cli(tmp_path / "cli", scripts_template)


@pytest.fixture
def runbook(cli: Cli) -> Path:
    """An opened run book, stage planning at align, recording one git repository."""
    return cli.open()
