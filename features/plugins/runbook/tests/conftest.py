"""The runbook command line in a sandbox of each test's own.

`cli` runs a copy of the skill's `scripts/` from an empty environment whose home,
temporary directory, and git settings sit inside the test's `tmp_path`, and whose
PATH holds git and what the test itself puts there.
"""

import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import plans
import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN / "skills/runbook/scripts"


@dataclass(frozen=True)
class Result:
    """One call's exit code and everything it printed."""

    code: int
    stdout: bytes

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
    """The command line, the sandbox it runs in, and a git repository on branch `trunk`."""

    def __init__(self, root: Path, skill: Path) -> None:
        self.root = root.resolve()
        self.home, self.data, self.bin = (self.root / name for name in ("home", "data", "bin"))
        for directory in (self.home, self.data, self.bin):
            directory.mkdir()
        self.skill = skill.resolve()
        self.script = self.skill / "scripts/runbook.py"
        git = shutil.which("git")
        assert git is not None, "these tests need git on PATH"
        (self.bin / "git").symlink_to(git)
        self.repo = self.repository("term-app")

    @property
    def env(self) -> dict[str, str]:
        return {
            "HOME": str(self.home),
            "PATH": str(self.bin),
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

    def repository(self, name: str) -> Path:
        """Make a git repository on branch `trunk` holding one empty commit."""
        path = self.root / name
        self.git(self.root, "init", "--quiet", "--initial-branch", "trunk", str(path))
        self.git(path, "commit", "--quiet", "--allow-empty", "-m", "first")
        return path

    def commit(self, subject: str) -> str:
        """Commit on the branch the repository has checked out, and return the commit's SHA."""
        self.git(self.repo, "commit", "--quiet", "--allow-empty", "-m", subject)
        return self.git(self.repo, "rev-parse", "HEAD")

    def python(self, *args: str, stdin: bytes = b"") -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, "-I", *args],
            env=self.env,
            cwd=self.root,
            input=stdin,
            capture_output=True,
            check=False,
        )

    def __call__(
        self,
        command: str,
        data: dict | None = None,
        *,
        runbook: Path | None = None,
        body: str | None = None,
        stdin: bytes | None = None,
        args: tuple[str, ...] = (),
    ) -> Result:
        """Run `command` with `data` as its JSON object and `body` below it, or with `stdin` alone."""
        argv = [*command.split(), *(["--runbook", str(runbook)] if runbook else []), *args]
        given = b"" if data is None else json.dumps(data).encode()
        if body is not None:
            given += f"\n\n{body}".encode()
        if stdin is not None:
            given = stdin
        result = self.python(str(self.script), *argv, stdin=given)
        assert result.stderr == b"", "a response leaves standard error empty"
        return Result(result.returncode, result.stdout)

    def ok(self, command: str, data: dict | None = None, **kwargs: object) -> dict:
        """Run a call that must succeed, and return its response."""
        result = self(command, data, **kwargs)
        assert result.code == 0, (command, result.stdout)
        assert result.response["ok"] is True, command
        return result.response

    def refused(
        self, command: str, data: dict | None = None, *, runbook: Path, **kwargs: object
    ) -> tuple[int, dict]:
        """Run a call that must be refused; return its exit code and its response without `ok`."""
        before = contents(runbook)
        result = self(command, data, runbook=runbook, **kwargs)
        response = result.response
        assert response.pop("ok") is False, (command, result.stdout)
        assert contents(runbook) == before, f"the refused `{command}` changed the run book"
        return result.code, response

    def open(self) -> Path:
        """Open a run book under `data` for the sandbox's repository."""
        response = self.ok(
            "open",
            {
                "name": "usage-meter",
                "directory": str(self.repo),
                "home_template": "{data}/{plan}.runbook",
                "plugin_data": str(self.data),
            },
        )
        return Path(response["runbook"])

    def plan(self, calls: plans.Calls) -> Path:
        """Open a run book and make each of `calls` on it in order."""
        runbook = self.open()
        for command, data in calls:
            self.ok(command, data, runbook=runbook)
        return runbook

    def approved(self, calls: plans.Calls) -> Path:
        """Open a run book, build the plan of `calls` in it, and carry it through approval."""
        runbook = self.plan([*calls, *plans.TO_EXIT])
        self.ok("publish", {"plan_mode_file": str(self.home / "quiet-otter.md")}, runbook=runbook)
        self.ok("approve", runbook=runbook)
        return runbook


def contents(runbook: Path) -> dict[str, bytes | None]:
    """Each path in the run book with its bytes, a directory's being None, the lock left out."""
    return {
        str(path.relative_to(runbook)): None if path.is_dir() else path.read_bytes()
        for path in sorted(runbook.rglob("*"))
        if path.name != ".state.lock"
    }


@pytest.fixture(scope="session")
def skill(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of the skill's `scripts/` with its bytecode compiled, which no test writes to."""
    copy = tmp_path_factory.mktemp("skill")
    shutil.copytree(SCRIPTS, copy / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run([sys.executable, "-I", "-m", "compileall", "-q", str(copy)], check=True)
    return copy


@pytest.fixture
def cli(tmp_path: Path, skill: Path) -> Cli:
    return Cli(tmp_path, skill)
