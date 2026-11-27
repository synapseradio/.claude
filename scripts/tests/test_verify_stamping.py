#!/usr/bin/env -S uv run --frozen
"""What a `scripts/verify/cli.py` run records as passed test files and logs to the shadow log.

In shadow mode a run selects and starts exactly what it did before stamps existed. It also
records each test file that passed whole and appends one line to `.stamps/shadow.jsonl`
counting how many of the subjects it ran were already fresh. Each case drives the runner
through a `Sandbox` and reads a run's outcome from its report, the tasks the stubs started,
and the next run's shadow line, whose `fresh_subjects` is what the earlier runs recorded.
"""

import importlib
import json
import os
import pathlib
import re
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import pytest
from verify_fixtures import FILES, RUN_TIMEOUT, VERIFY_DIR, Sandbox, load_cli
from verify_stubs import (
    install_real_pytest,
    install_sleeper,
    is_alive,
    kill_leftovers,
    sleeper_pids,
)

SHADOW_KEYS = ["at", "scope", "run", "fresh", "fresh_subjects"]

PYTEST_FILES = [
    "pkg_a/tests/test_a1.py",
    "pkg_a/tests/test_a2.py",
    "pkg_a/tests/test_a3.py",
    "pkg_b/tests/test_b1.py",
]
BATS_FILES = ["shell/tests/one.bats", "shell/tests/two.bats"]
MOD_SUBJECT = "suite:mod-gauge"
ALL_SUBJECTS = sorted([*PYTEST_FILES, *BATS_FILES, MOD_SUBJECT])

BATS_ONE_FAILURE = """\
1..2
ok 1 first case passes
not ok 2 second case fails
# (in test file shell/tests/two.bats, line 2)
"""

UNIT_MANIFEST = """\
[[job]]
name = "unit"
kind = "pytest"
tests = ["pkg/tests"]
sources = ["pkg/**", "pyproject.toml"]
langs = ["py"]
"""

FAIL_SWITCH = "STAMPING_TEST_FAIL"


# Stamps depend on every file git lists under a suite. A scratch repository that left pytest's
# bytecode unignored would list it, and the bytecode is newer than the stamp its own run records.
IGNORED = "node_modules/\n__pycache__/\n"


def stamp_support_files() -> dict[str, str]:
    """The files every stamp depends on, copied from this repository into the scratch one."""
    copied = {}
    for name in ("stamps.mk", "tasks.py"):
        source = VERIFY_DIR / name
        if source.is_file():
            copied[f"scripts/verify/{name}"] = source.read_text(encoding="utf-8")
    return copied


def unit_files(tests: dict[str, str]) -> dict[str, str]:
    """A scratch repository whose one pytest suite, `unit`, holds the given files under pkg/tests."""
    return {
        ".gitignore": IGNORED,
        "pyproject.toml": '[project]\nname = "proj"\n',
        "pkg/src/lib.py": "VALUE = 1\n",
        "scripts/verify/jobs.toml": UNIT_MANIFEST,
        **stamp_support_files(),
        **{f"pkg/tests/{name}": text for name, text in tests.items()},
    }


STAMPED_FILES = {**FILES, ".gitignore": IGNORED, **stamp_support_files()}


@dataclass
class Stamped:
    """A sandbox whose runs find the GNU make 4 at `make`."""

    sb: Sandbox
    make: str

    @property
    def env(self) -> dict[str, str]:
        return {"VERIFY_MAKE": self.make}

    def run(self, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        return self.sb.run(*args, extra_env={**self.env, **(env or {})})

    def report(self, *args: str, env: dict[str, str] | None = None) -> dict:
        """The JSON report of a run."""
        return json.loads(self.run(*args, "--json", env=env).stdout)

    def shadow(self) -> list[dict]:
        return shadow_lines(self.sb)


def shadow_lines(sb: Sandbox) -> list[dict]:
    path = sb.repo / ".stamps" / "shadow.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def commands(report: dict) -> dict[str, list[str]]:
    """The command each suite of a report ran, by suite name."""
    return {suite["name"]: suite["command"] for suite in report["suites"]}


def system_make_major() -> int | None:
    make = pathlib.Path("/usr/bin/make")
    if not make.exists():
        return None
    result = subprocess.run(
        [str(make), "--version"],
        env={"PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
        timeout=RUN_TIMEOUT,
    )
    first = result.stdout.splitlines()[:1]
    found = re.match(r"GNU Make (\d+)", first[0]) if first else None
    return int(found[1]) if found else None


def wait_for_stamps(sb: Sandbox, count: int, timeout: float = 10) -> None:
    """Wait until `count` `.ok` files exist under `.stamps`, so an interrupt lands after the finished tasks settled."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if len(list((sb.repo / ".stamps").rglob("*.ok"))) >= count:
            return
        time.sleep(0.05)


@pytest.fixture
def make4() -> str:
    load_cli()
    stamps = importlib.import_module("stamps")
    found = stamps.find_make(os.environ)
    if isinstance(found, stamps.Off):
        pytest.skip(f"needs GNU make 4; run make tools ({found.reason})")
    return found


@pytest.fixture
def stamped(tmp_path, make4) -> Callable[..., Stamped]:
    def build(files: dict[str, str], *, real_pytest: bool = False) -> Stamped:
        sb = Sandbox(tmp_path, files)
        if real_pytest:
            install_real_pytest(sb)
        return Stamped(sb, make4)

    return build


class TestTwoRunsWithNothingChanged:
    def test_the_second_run_starts_the_same_tasks_and_counts_every_subject_fresh(
        self, stamped
    ) -> None:
        st = stamped(STAMPED_FILES, real_pytest=True)

        first = st.report("test")
        second = st.report("test")

        assert (first["exit"], second["exit"]) == (0, 0), "both runs pass"
        assert commands(second) == commands(first), (
            "shadow mode leaves selection alone, so the second run starts what the first did"
        )
        lines = st.shadow()
        assert len(lines) == 2, f"each run appends one shadow line: {lines}"
        line = lines[-1]
        assert list(line) == SHADOW_KEYS, f"the shadow-log keys, in order: {list(line)}"
        assert datetime.fromisoformat(line["at"]).microsecond == 0, (
            f"`at` is ISO 8601 to the second: {line['at']}"
        )
        assert isinstance(line["scope"], str), line["scope"]
        assert (line["run"], line["fresh"]) == (len(ALL_SUBJECTS), len(ALL_SUBJECTS)), (
            f"every subject the second run ran was fresh: {line}"
        )
        assert line["fresh_subjects"] == ALL_SUBJECTS


class TestATestFileRewrittenBetweenRuns:
    def test_it_is_the_one_subject_missing_from_fresh_and_selection_is_unchanged(
        self, stamped
    ) -> None:
        st = stamped(STAMPED_FILES, real_pytest=True)
        rewritten = "pkg_a/tests/test_a2.py"

        first = st.report("test")
        st.sb.write(rewritten, "def test_two():\n    assert 1 + 1 == 2\n")
        second = st.report("test")

        assert second["exit"] == 0, "the rewritten file still passes"
        assert commands(second) == commands(first), (
            "the run still starts every task the first did; shadow mode skips nothing"
        )
        line = st.shadow()[-1]
        assert line["run"] == len(ALL_SUBJECTS), line
        assert line["fresh_subjects"] == [s for s in ALL_SUBJECTS if s != rewritten], (
            f"only the rewritten file reads stale: {line}"
        )
        assert line["fresh"] == len(ALL_SUBJECTS) - 1, line


class TestAPytestSuiteWithBrokenFiles:
    def test_only_the_passing_file_is_fresh_next_run(self, stamped) -> None:
        st = stamped(
            unit_files(
                {
                    "test_passes.py": "def test_passes():\n    pass\n",
                    "test_fails.py": "def test_fails():\n    assert False, 'boom'\n",
                    "test_setup_errors.py": (
                        "import pytest\n\n\n@pytest.fixture\ndef broken():\n"
                        "    raise RuntimeError('setup')\n\n\n"
                        "def test_uses_broken(broken):\n    pass\n"
                    ),
                    "test_teardown_errors.py": (
                        "import pytest\n\n\n@pytest.fixture\ndef leaky():\n"
                        "    yield\n    raise RuntimeError('teardown')\n\n\n"
                        "def test_uses_leaky(leaky):\n    pass\n"
                    ),
                }
            ),
            real_pytest=True,
        )

        first = st.report("test")
        st.report("test")

        assert first["exit"] == 1, "the broken files fail the run"
        line = st.shadow()[-1]
        assert line["run"] == 4, line
        assert line["fresh_subjects"] == ["pkg/tests/test_passes.py"], (
            f"a failing test, a setup error, and a teardown error each leave their file stale: {line}"
        )


class TestABatsSuiteAndAModSuite:
    def test_a_failing_bats_suite_records_no_file_and_a_passing_mod_suite_records_itself(
        self, stamped
    ) -> None:
        st = stamped(STAMPED_FILES)
        st.sb.respond("bats", "shell", BATS_ONE_FAILURE, exit_code=1)

        first = st.report("test", "shell", "mod")
        st.report("test", "shell", "mod")

        assert first["exit"] == 1, "the failing bats suite fails the run"
        assert len(st.sb.calls("bats")) == 2, (
            "two runs started the bats suite once each, as one task, in shadow mode"
        )
        line = st.shadow()[-1]
        assert line["run"] == len(BATS_FILES) + 1, line
        assert line["fresh_subjects"] == [MOD_SUBJECT], (
            f"no bats file is fresh and the mod suite is: {line}"
        )


class TestAFilteredRun:
    def test_a_k_run_writes_no_line_adds_no_subject_and_forgets_a_file_that_failed(
        self, stamped
    ) -> None:
        st = stamped(
            unit_files(
                {
                    "test_steady.py": "def test_steady_cond():\n    pass\n",
                    "test_flaky.py": (
                        "import os\n\n\ndef test_flaky_cond():\n"
                        f"    assert not os.environ.get({FAIL_SWITCH!r}), 'told to fail'\n"
                    ),
                    "test_untouched.py": "def test_untouched_cond():\n    pass\n",
                }
            ),
            real_pytest=True,
        )
        st.report("test", "pkg/tests/test_steady.py", "pkg/tests/test_flaky.py")
        lines_before = st.shadow()

        filtered = st.report("test", "-k", "cond", env={FAIL_SWITCH: "1"})
        lines_after_filtered = st.shadow()
        st.report("test")

        assert filtered["exit"] == 1, "the flaky file fails under -k"
        assert lines_after_filtered == lines_before, "a -k run appends no shadow line"
        assert st.shadow()[-1]["fresh_subjects"] == ["pkg/tests/test_steady.py"], (
            "the file that passed under -k stays unrecorded, and the file that failed under -k "
            f"lost its stamp: {st.shadow()[-1]}"
        )


class TestOnlyGnuMake3Reachable:
    def test_the_run_is_unchanged_logs_nothing_and_notes_make_tools(self, tmp_path) -> None:
        if system_make_major() != 3:
            pytest.skip("needs /usr/bin/make to be GNU Make 3.x, the only make the sandbox reaches")
        sb = Sandbox(tmp_path, STAMPED_FILES)

        result = sb.run("test")

        assert result.returncode == 0, f"exit {result.returncode}: {result.stderr}"
        assert sorted(call["prog"] for call in sb.calls()) == ["bats", "claude", "uv", "uv"], (
            "the run starts the four suites of the scratch manifest, as it did without stamps"
        )
        assert shadow_lines(sb) == [], "a run with stamps off writes no shadow line"
        noted = [
            line
            for line in (result.stdout + result.stderr).splitlines()
            if "stamps off" in line and "make tools" in line
        ]
        assert noted, (
            f"no note holds `stamps off` and `make tools`:\n{result.stdout}{result.stderr}"
        )


class TestAnInterruptedRun:
    def test_the_finished_task_leaves_its_files_fresh_and_the_unfinished_one_not(
        self, stamped
    ) -> None:
        st = stamped(STAMPED_FILES)
        install_sleeper(st.sb, "claude")
        process = st.sb.popen("test", "shell", "mod", extra_env=st.env)
        pids: list[int] = []
        try:
            pids = sleeper_pids(st.sb)
            wait_for_stamps(st.sb, len(BATS_FILES))
            process.send_signal(signal.SIGINT)
            process.communicate(timeout=RUN_TIMEOUT)
            alive = [pid for pid in pids if is_alive(pid)]
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=RUN_TIMEOUT)
            kill_leftovers(pids)
        st.sb.install_stub(st.sb.stubs / "claude")

        st.report("test", "shell", "mod")

        assert process.returncode == 130, f"exit {process.returncode}"
        assert alive == [], f"processes {alive} outlived the interrupted run"
        line = st.shadow()[-1]
        assert line["fresh_subjects"] == BATS_FILES, (
            f"the bats task finished and the mod task did not: {line}"
        )


class TestAListRun:
    def test_it_writes_no_shadow_line_and_changes_no_stamp(self, stamped) -> None:
        st = stamped(STAMPED_FILES)

        listed_first = st.run("test", "shell", "mod", "--list")
        no_line_after_first_list = st.shadow()
        st.report("test", "shell", "mod")
        first_line = st.shadow()[-1]
        listed_again = st.run("test", "shell", "mod", "--list")
        st.report("test", "shell", "mod")

        assert (listed_first.returncode, listed_again.returncode) == (0, 0), "--list exits 0"
        assert no_line_after_first_list == [], "--list on a fresh worktree writes no shadow line"
        assert first_line["fresh_subjects"] == [], f"--list recorded a stamp: {first_line}"
        lines = st.shadow()
        assert len(lines) == 2, f"only the two real runs wrote a line: {lines}"
        assert lines[-1]["fresh_subjects"] == sorted([*BATS_FILES, MOD_SUBJECT]), (
            f"--list on stamped files forgot a stamp: {lines[-1]}"
        )


class TestLintAndFmtRuns:
    def test_they_write_no_shadow_line_and_change_no_stamp(self, stamped) -> None:
        st = stamped(STAMPED_FILES)
        st.report("test", "shell", "mod")

        linted = st.run("lint")
        formatted = st.run("fmt")
        st.report("test", "shell", "mod")

        assert linted.returncode == 0, f"lint exit {linted.returncode}: {linted.stderr}"
        assert formatted.returncode == 0, f"fmt exit {formatted.returncode}: {formatted.stderr}"
        lines = st.shadow()
        assert len(lines) == 2, f"only the two test runs wrote a line: {lines}"
        assert lines[-1]["fresh_subjects"] == sorted([*BATS_FILES, MOD_SUBJECT]), (
            f"lint or fmt changed a stamp: {lines[-1]}"
        )
