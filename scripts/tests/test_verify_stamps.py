#!/usr/bin/env -S uv run --frozen
"""The stamp layer's promises: which test files a recorded pass still covers.

A stamp that outlives a change to what its file tests lets a push skip a test no
CI repeats, so each case here edits a scratch repository the way a person
would and reads which subjects `stamps.policy_for` then calls fresh. The
expected sets come from the stamps-api contract and the design's States and
Data flow sections: a recorded pass stays fresh until its test file, a shared
source of its suite, or a file that defines how a suite runs changes after the
run started.

Make-backed cases drive a real GNU make 4 and skip where `find_make` finds none.
"""

import importlib
import os
import pathlib
import re
import subprocess
import sys
from collections.abc import Callable, Iterable
from types import ModuleType
from typing import Any

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
VERIFY_DIR = ROOT / "scripts" / "verify"
sys.path.insert(0, str(VERIFY_DIR))

events = importlib.import_module("events")
manifest_module = importlib.import_module("manifest")
repo_module = importlib.import_module("repo")
tasks = importlib.import_module("tasks")

TestFile = tasks.TestFile
WholeSuite = tasks.WholeSuite

JOBS_TOML = "scripts/verify/jobs.toml"
GLOBAL_PREREQUISITES = (JOBS_TOML, "scripts/verify/tasks.py", "scripts/verify/stamps.mk")
REJECTED_CHARACTERS = (" ", ":", "#", "$", "%", "\\", "*", "?", "[", "]", ";", "=")

MANIFEST = """\
[[job]]
name = "alpha"
kind = "pytest"
tests = ["alpha/tests"]
sources = ["alpha/**"]
langs = ["py"]

[[job]]
name = "beta"
kind = "bats"
tests = ["beta/tests"]
sources = ["beta/**"]
langs = ["bats", "sh"]

[[job]]
name = "gamma"
kind = "mod"
tests = ["gamma"]
sources = ["gamma/**"]
langs = ["ts"]
"""

FILES = {
    JOBS_TOML: MANIFEST,
    "alpha/lib.py": "VALUE = 1\n",
    "alpha/tests/test_one.py": "def test_one(): ...\n",
    "alpha/tests/test_two.py": "def test_two(): ...\n",
    "beta/helper.sh": "helper() { :; }\n",
    "beta/tests/one.bats": "@test one { :; }\n",
    "beta/tests/two.bats": "@test two { :; }\n",
    "gamma/util.ts": "export const value = 1;\n",
    "gamma/a.test.ts": "// a\n",
    "gamma/b.test.ts": "// b\n",
}

ALPHA_ONE = TestFile("alpha/tests/test_one.py")
ALPHA_TWO = TestFile("alpha/tests/test_two.py")
BETA_ONE = TestFile("beta/tests/one.bats")
BETA_TWO = TestFile("beta/tests/two.bats")
GAMMA = WholeSuite("gamma")
ALPHA = frozenset({ALPHA_ONE, ALPHA_TWO})
EVERYTHING = frozenset({ALPHA_ONE, ALPHA_TWO, BETA_ONE, BETA_TWO, GAMMA})

GITCONFIG = (
    "[user]\n\tname = t\n\temail = t@t\n"
    "[init]\n\tdefaultBranch = main\n"
    "[commit]\n\tgpgsign = false\n"
)
GIT_LOCATORS = ("GIT_DIR", "GIT_INDEX_FILE", "GIT_PREFIX", "GIT_WORK_TREE", "GIT_COMMON_DIR")


@pytest.fixture
def stamps() -> ModuleType:
    return importlib.import_module("stamps")


@pytest.fixture
def isolated_home(tmp_path, monkeypatch) -> dict[str, str]:
    """Point HOME, XDG_*, and git's config into tmp_path; return them as an environment."""
    home = tmp_path / "home"
    home.mkdir()
    gitconfig = tmp_path / "gitconfig"
    gitconfig.write_text(GITCONFIG)
    env = {
        "HOME": str(home),
        "XDG_CACHE_HOME": str(tmp_path / "xdg-cache"),
        "XDG_CONFIG_HOME": str(tmp_path / "xdg-config"),
        "XDG_DATA_HOME": str(tmp_path / "xdg-data"),
        "XDG_STATE_HOME": str(tmp_path / "xdg-state"),
        "GIT_CONFIG_GLOBAL": str(gitconfig),
        "GIT_CONFIG_NOSYSTEM": "1",
        "LANG": "C.UTF-8",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    for key in GIT_LOCATORS:
        monkeypatch.delenv(key, raising=False)
    return env


@pytest.fixture
def make4(stamps) -> str:
    found = stamps.find_make(os.environ)
    if isinstance(found, stamps.Off):
        pytest.skip(f"needs a GNU make 4; run make tools ({found.reason})")
    return found


class Scratch:
    """A scratch git repository holding a manifest, three suites, and the files make reads."""

    def __init__(self, stamps, root: pathlib.Path, env: dict[str, str]) -> None:
        self.stamps = stamps
        self.root = root
        self.env = env
        files = dict(FILES)
        for name in ("tasks.py", "stamps.mk"):
            files[f"scripts/verify/{name}"] = (VERIFY_DIR / name).read_text()
        for path, text in files.items():
            self.write(path, text)
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "scratch")

    def git(self, *args: str) -> str:
        done = subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        )
        return done.stdout

    def write(self, path: str, text: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def edit(self, path: str) -> None:
        """Rewrite a file the way an edit does: new content, a newer modification time."""
        with (self.root / path).open("a") as handle:
            handle.write("\n# edited\n")

    def policy(self, mode: str = "honor", env: dict[str, str] | None = None) -> Any:
        repo = repo_module.Repo.at(self.root)
        manifest = manifest_module.load(self.root / JOBS_TOML)
        return self.stamps.policy_for(repo, manifest, env or self.env, mode)

    def fresh(self, env: dict[str, str] | None = None) -> frozenset:
        policy = self.policy("honor", env)
        assert isinstance(policy, self.stamps.Honor), f"expected Honor, got {policy}"
        return policy.fresh

    def run_passing(self, passed: Iterable, during: Callable[[], None] | None = None) -> None:
        """One whole run over every subject in which exactly `passed` passed."""
        stamps = self.stamps
        repo = repo_module.Repo.at(self.root)
        policy = stamps.before_run(repo, self.env, self.policy(), EVERYTHING)
        with stamps.run_marker(repo, policy):
            if during is not None:
                during()
            outcome = stamps.Verdict(passed=frozenset(passed), failed=frozenset())
            policy = stamps.settle(repo, self.env, policy, outcome)
        assert isinstance(policy, stamps.Honor), f"expected Honor after the run, got {policy}"


@pytest.fixture
def scratch(stamps, make4, isolated_home, tmp_path) -> Scratch:
    root = tmp_path / "proj"
    root.mkdir()
    env = {"PATH": "/usr/bin:/bin", "VERIFY_MAKE": make4, **isolated_home}
    return Scratch(stamps, root.resolve(), env)


def first_line(program: str) -> str:
    done = subprocess.run([program, "--version"], capture_output=True, text=True, check=True)
    return done.stdout.splitlines()[0]


class TestFindingGnuMake:
    def test_only_the_bundled_make_3_is_turned_down_with_a_note_to_run_make_tools(
        self, stamps
    ) -> None:
        version = re.match(r"GNU Make (\d+\.\d+)", first_line("/usr/bin/make"))
        if version is None or int(version.group(1).split(".")[0]) >= 4:
            pytest.skip("this machine's /usr/bin/make is not an older GNU make")

        found = stamps.find_make({"PATH": "/usr/bin:/bin"})

        assert isinstance(found, stamps.Off), f"expected Off, got {found}"
        assert f"/usr/bin/make {version.group(1)}" in found.reason
        assert found.reason.endswith("run make tools")

    def test_verify_make_names_the_make_to_use(self, stamps, make4) -> None:
        found = stamps.find_make({"PATH": "/usr/bin:/bin", "VERIFY_MAKE": make4})

        assert found == make4


class TestAFreshRepository:
    def test_nothing_is_fresh_and_git_never_sees_what_was_written(self, scratch) -> None:
        policy = scratch.policy()

        assert isinstance(policy, scratch.stamps.Honor), f"expected Honor, got {policy}"
        assert policy.fresh == frozenset(), "a repository with no run has no fresh subject"
        assert scratch.git("ls-files", "--others", "--exclude-standard") == "", (
            "something written is visible to git as untracked"
        )
        assert scratch.git("status", "--porcelain", "--ignored").splitlines() == ["!! .stamps/"], (
            "something outside .stamps/ was written or changed"
        )


class TestARecordedPass:
    def test_keeps_only_the_file_that_passed_fresh(self, scratch) -> None:
        scratch.run_passing({ALPHA_ONE})

        assert scratch.fresh() == {ALPHA_ONE}

    def test_is_stale_for_a_test_file_edited_while_the_run_was_going(self, scratch) -> None:
        scratch.run_passing(
            {ALPHA_ONE, ALPHA_TWO},
            during=lambda: scratch.edit("alpha/tests/test_one.py"),
        )

        assert scratch.fresh() == {ALPHA_TWO}

    def test_goes_stale_for_every_test_file_of_a_suite_whose_shared_source_changed(
        self, scratch
    ) -> None:
        scratch.run_passing(EVERYTHING)
        assert scratch.fresh() == EVERYTHING, "the run did not leave every subject fresh"

        scratch.edit("alpha/lib.py")

        assert scratch.fresh() == EVERYTHING - ALPHA

    def test_goes_stale_for_every_test_file_of_a_suite_whose_shared_source_is_deleted(
        self, scratch
    ) -> None:
        scratch.run_passing(EVERYTHING)
        assert scratch.fresh() == EVERYTHING, "the run did not leave every subject fresh"

        (scratch.root / "alpha/lib.py").unlink()

        assert scratch.fresh() == EVERYTHING - ALPHA

    @pytest.mark.parametrize("path", GLOBAL_PREREQUISITES)
    def test_goes_stale_for_every_subject_when_a_file_defining_how_suites_run_changes(
        self, scratch, path
    ) -> None:
        scratch.run_passing(EVERYTHING)
        assert scratch.fresh() == EVERYTHING, "the run did not leave every subject fresh"

        scratch.edit(path)

        assert scratch.fresh() == frozenset()

    @pytest.mark.parametrize("path", ["gamma/a.test.ts", "gamma/util.ts"])
    def test_covers_a_mod_suite_only_until_any_file_the_suite_owns_changes(
        self, scratch, path
    ) -> None:
        scratch.run_passing(EVERYTHING)
        assert GAMMA in scratch.fresh(), "the run did not leave the mod suite fresh"

        scratch.edit(path)

        assert scratch.fresh() == EVERYTHING - {GAMMA}

    def test_is_unaffected_by_the_make_variables_make_hands_a_recipe(self, scratch) -> None:
        scratch.run_passing({ALPHA_ONE})
        inside_make = {**scratch.env, "MAKEFLAGS": " -- ARGS=--force", "MAKELEVEL": "1"}

        assert scratch.fresh(inside_make) == scratch.fresh() == {ALPHA_ONE}


class TestANarrowedRun:
    def test_forgets_each_failed_subject_and_records_no_pass(self, scratch) -> None:
        stamps = scratch.stamps
        scratch.run_passing(ALPHA)
        repo = repo_module.Repo.at(scratch.root)
        narrowed = scratch.policy("narrowed")
        assert isinstance(narrowed, stamps.Narrowed), f"expected Narrowed, got {narrowed}"

        with stamps.run_marker(repo, narrowed):
            outcome = stamps.Verdict(passed=frozenset({BETA_ONE}), failed=frozenset({ALPHA_ONE}))
            stamps.settle(repo, scratch.env, narrowed, outcome)

        assert scratch.fresh() == {ALPHA_TWO}


class TestAPathMakeCannotHold:
    @pytest.mark.parametrize("character", REJECTED_CHARACTERS)
    def test_turns_stamps_off_and_names_the_path(self, scratch, character) -> None:
        path = f"alpha/tests/test_a{character}b.py"
        scratch.write(path, "def test_x(): ...\n")

        policy = scratch.policy()

        assert isinstance(policy, scratch.stamps.Off), f"expected Off, got {policy}"
        assert path in policy.reason


class TestVerdict:
    @staticmethod
    def task(kind: str, subjects: tuple) -> tasks.Task:
        return tasks.Task(name="suite", kind=kind, wants=1, command=["true"], subjects=subjects)

    @staticmethod
    def ended(file: str, outcome: str) -> events.TestEnded:
        return events.TestEnded(suite="suite", file=file, name="t", outcome=outcome, seconds=0.1)

    @pytest.mark.parametrize(
        ("kind", "subjects"),
        [("bats", (BETA_ONE, BETA_TWO)), ("mod", (GAMMA,))],
        ids=["bats", "mod"],
    )
    def test_of_a_bats_or_mod_task_follows_its_exit_status(self, stamps, kind, subjects) -> None:
        task = self.task(kind, subjects)
        everything = frozenset(subjects)

        assert stamps.verdict(task, 0, []) == stamps.Verdict(everything, frozenset())
        assert stamps.verdict(task, 1, []) == stamps.Verdict(frozenset(), everything)

    @pytest.mark.parametrize("code", [0, 1])
    def test_of_a_pytest_task_at_exit_0_or_1_follows_each_files_test_outcomes(
        self, stamps, code
    ) -> None:
        passes, mixed, silent, skipped, fails = (
            TestFile(f"alpha/tests/test_{name}.py")
            for name in ("passes", "mixed", "silent", "skipped", "fails")
        )
        task = self.task("pytest", (passes, mixed, silent, skipped, fails))
        ended = [
            self.ended(passes.path, "pass"),
            self.ended(passes.path, "pass"),
            self.ended(mixed.path, "pass"),
            self.ended(mixed.path, "fail"),
            self.ended(skipped.path, "skip"),
            self.ended(fails.path, "fail"),
        ]

        assert stamps.verdict(task, code, ended) == stamps.Verdict(
            passed=frozenset({passes}), failed=frozenset({mixed, fails})
        ), "only a file with a pass and no fail passed; a file with a fail failed"

    @pytest.mark.parametrize("code", [2, 3, 4, 5])
    def test_of_a_pytest_task_at_any_other_exit_passes_nothing(self, stamps, code) -> None:
        passes = TestFile("alpha/tests/test_passes.py")
        fails = TestFile("alpha/tests/test_fails.py")
        task = self.task("pytest", (passes, fails))
        ended = [self.ended(passes.path, "pass"), self.ended(fails.path, "fail")]

        assert stamps.verdict(task, code, ended) == stamps.Verdict(
            passed=frozenset(), failed=frozenset({fails})
        )

    @pytest.mark.parametrize("code", [0, 1])
    def test_of_a_lint_task_is_empty(self, stamps, code) -> None:
        task = self.task("lint", ())

        assert stamps.verdict(task, code, []) == stamps.Verdict(frozenset(), frozenset())
