"""Stamps of passed test files: GNU make decides which are stale, and this module feeds and calls it."""

import os
import re
import shutil
import subprocess
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

from events import TestEnded
from manifest import Manifest, Suite
from repo import Repo
from scope import suite_test_files
from tasks import Subject, Task, TestFile, WholeSuite

type Mode = Literal["honor", "force", "narrowed"]

STAMPS_DIR = ".stamps"
MAKEFILE = "scripts/verify/stamps.mk"
GLOBAL_PREREQUISITES = ("scripts/verify/jobs.toml", "scripts/verify/tasks.py", MAKEFILE)
MAKE_STATE = ("MAKEFLAGS", "MFLAGS", "GNUMAKEFLAGS", "MAKELEVEL")
MAKE_TIMEOUT_SECONDS = 30
MAKE_VERSION_TIMEOUT_SECONDS = 10
MIN_MAKE_MAJOR = 4
# Characters make reads as syntax in a prerequisite or target word.
# https://www.gnu.org/software/make/manual/html_node/Rule-Syntax.html
UNHOLDABLE = re.compile(r"[\s:#$%\\*?\[\];=]")
VERSION_LINE = re.compile(r"GNU Make (\d+(?:\.\d+)*)")


@dataclass(frozen=True)
class Honor:
    make: str
    fresh: frozenset[Subject]


@dataclass(frozen=True)
class Force:
    make: str


@dataclass(frozen=True)
class Narrowed:
    make: str


@dataclass(frozen=True)
class Off:
    """The run behaves as it does without stamps; `reason` is one line for the runner's note."""

    reason: str


type Policy = Honor | Force | Narrowed | Off


@dataclass(frozen=True)
class Verdict:
    passed: frozenset[Subject]
    failed: frozenset[Subject]


@dataclass(frozen=True)
class Plan:
    """The files make reads, as text keyed by repository-relative path, and the subject each stamp covers."""

    files: Mapping[str, str]
    subjects: Mapping[str, Subject]


def stamp_path(subject: Subject) -> str:
    match subject:
        case TestFile(path):
            return f"{STAMPS_DIR}/test/{path}.ok"
        case WholeSuite(name):
            return f"{STAMPS_DIR}/suite/{name}.ok"


type RunFailure = OSError | subprocess.TimeoutExpired


def run_captured(
    argv: Sequence[str], env: Mapping[str, str], timeout: int, cwd: Path | None = None
) -> subprocess.CompletedProcess[str] | RunFailure:
    """A finished program's captured output, or the error that kept it from finishing."""
    try:
        return subprocess.run(
            argv,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
            env=dict(env),
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return error


def gnu_make_version(program: str, env: Mapping[str, str]) -> str | None:
    """The version a program's `--version` first line reports, or None where it is no GNU make."""
    done = run_captured([program, "--version"], env, MAKE_VERSION_TIMEOUT_SECONDS)
    if isinstance(done, OSError | subprocess.TimeoutExpired):
        return None
    lines = done.stdout.splitlines()
    found = VERSION_LINE.match(lines[0]) if lines else None
    return found.group(1) if found else None


def find_make(env: Mapping[str, str]) -> str | Off:
    """VERIFY_MAKE, then gmake, then make, each through `which` on env's PATH: the first GNU make 4 or later."""
    names = [name for name in (env.get("VERIFY_MAKE"), "gmake", "make") if name]
    rejected: list[str] = []
    seen: set[str] = set()
    for name in names:
        program = shutil.which(name, path=env.get("PATH", ""))
        if program is None or program in seen:
            continue
        seen.add(program)
        version = gnu_make_version(program, env)
        if version is not None and int(version.split(".")[0]) >= MIN_MAKE_MAJOR:
            return program
        rejected.append(f"{program} {version or 'not GNU make'}")
    found = ", ".join(rejected) or "none"
    return Off(f"no GNU make {MIN_MAKE_MAJOR} on PATH (found {found}); run make tools")


def plan_stamps(repo: Repo, manifest: Manifest) -> Plan | Off:
    """Every file make reads: the shared-source lists, then deps.mk naming each stamp's prerequisites."""
    lines = [f"STAMP_GLOBAL := {' '.join(GLOBAL_PREREQUISITES)}"]
    files = {f"{STAMPS_DIR}/.gitignore": "*\n"}
    subjects: dict[str, Subject] = {}
    existing = [
        PurePosixPath(path)
        for path in sorted(repo.files)
        if repo.exists(path) and not is_bytecode(path)
    ]
    for suite in manifest.suites:
        planned = plan_suite(repo, existing, suite)
        if isinstance(planned, Off):
            return planned
        listing, suite_lines, suite_subjects = planned
        files[f"{STAMPS_DIR}/list/{suite.name}.list"] = listing
        lines.extend(suite_lines)
        subjects.update(suite_subjects)
    lines.append(f"ALL_STAMPS := {' '.join(subjects)}")
    files[f"{STAMPS_DIR}/deps.mk"] = "\n".join(lines) + "\n"
    return Plan(files, subjects)


def is_bytecode(path: str) -> bool:
    """Whether a path is Python bytecode, which a test run writes and no stamp should depend on."""
    pure = PurePosixPath(path)
    return "__pycache__" in pure.parts or pure.suffix == ".pyc"


def plan_suite(
    repo: Repo, existing: Sequence[PurePosixPath], suite: Suite
) -> tuple[str, list[str], dict[str, Subject]] | Off:
    """A suite's list file text, its deps.mk lines, and the stamps those lines name, from the sorted files that exist."""
    tests = suite_test_files(repo, suite)
    shared = [
        str(path) for path in existing if suite.owns(path) and not suite.holds_test_file(str(path))
    ]
    if suite.runner == "mod":
        shared = sorted({*shared, *tests})
    for word in (f"{STAMPS_DIR}/list/{suite.name}", *shared, *tests):
        if UNHOLDABLE.search(word):
            return Off(f"make cannot hold the path '{word}'")
    variable = f"SHARED_{suite.name}"
    listing = "".join(f"{path}\n" for path in shared)
    lines = [f"{variable} := {STAMPS_DIR}/list/{suite.name}.list {' '.join(shared)}"]
    subjects: dict[str, Subject] = {}
    if suite.runner == "mod":
        subject = WholeSuite(suite.name)
        subjects[stamp_path(subject)] = subject
        lines.append(f"{stamp_path(subject)}: $({variable}) $(STAMP_GLOBAL)")
        return listing, lines, subjects
    for path in tests:
        subject = TestFile(path)
        subjects[stamp_path(subject)] = subject
        lines.append(f"{stamp_path(subject)}: {path} $({variable}) $(STAMP_GLOBAL)")
    return listing, lines, subjects


def write_if_changed(path: Path, text: str) -> None:
    """Write through a temporary file and `os.replace`, leaving the file's modification time alone when it already holds `text`."""
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def call_make(make: str, repo: Repo, env: Mapping[str, str], *args: str) -> str | Off:
    """Make's stdout, or Off carrying the first line of its stderr where it exits non-zero."""
    clean = {key: value for key, value in env.items() if key not in MAKE_STATE}
    argv = [make, "-s", "-r", "-R", "--no-print-directory", "-f", MAKEFILE, *args]
    done = run_captured(argv, clean, MAKE_TIMEOUT_SECONDS, repo.root)
    if isinstance(done, OSError | subprocess.TimeoutExpired):
        return Off(f"{make}: {done}")
    if done.returncode != 0:
        first = next(iter(done.stderr.splitlines()), "")
        return Off(first or f"{make} exited {done.returncode}")
    return done.stdout


def stale_stamps(make: str, repo: Repo, env: Mapping[str, str], plan: Plan) -> frozenset[str] | Off:
    output = call_make(make, repo, env, "query")
    if isinstance(output, Off):
        return output
    stale = frozenset(line for line in output.splitlines() if line)
    for stamp in sorted(stale):
        if stamp not in plan.subjects:
            return Off(f"make listed '{stamp}', which names no generated stamp")
    return stale


def policy_for(repo: Repo, manifest: Manifest, env: Mapping[str, str], mode: Mode) -> Policy:
    """Generate make's inputs, then under "honor" ask which subjects are fresh."""
    make = find_make(env)
    if isinstance(make, Off):
        return make
    plan = plan_stamps(repo, manifest)
    if isinstance(plan, Off):
        return plan
    for relative, text in plan.files.items():
        write_if_changed(repo.root / relative, text)
    match mode:
        case "force":
            return Force(make)
        case "narrowed":
            return Narrowed(make)
        case "honor":
            stale = stale_stamps(make, repo, env, plan)
            if isinstance(stale, Off):
                return stale
            return Honor(
                make,
                frozenset(
                    subject for stamp, subject in plan.subjects.items() if stamp not in stale
                ),
            )


def fresh(policy: Policy) -> frozenset[Subject]:
    match policy:
        case Honor(fresh=subjects):
            return subjects
        case Force() | Narrowed() | Off():
            return frozenset()


def sorted_stamps(repo: Repo, subjects: Iterable[Subject]) -> list[Path]:
    return [repo.root / stamp for stamp in sorted(stamp_path(subject) for subject in subjects)]


def change_stamps(
    repo: Repo, subjects: Iterable[Subject], change: Callable[[list[Path]], None]
) -> Off | None:
    """Apply `change` to the given subjects' stamp files, Off carrying the reason where the file system refuses."""
    stamps = sorted_stamps(repo, subjects)
    if not stamps:
        return None
    try:
        change(stamps)
    except OSError as error:
        return Off(f"cannot update stamps: {error}")
    return None


def forget(repo: Repo, subjects: Iterable[Subject]) -> Off | None:
    def unlink(stamps: list[Path]) -> None:
        for stamp in stamps:
            stamp.unlink(missing_ok=True)

    return change_stamps(repo, subjects, unlink)


def marker_path(repo: Repo) -> Path:
    return repo.root / STAMPS_DIR / "run" / str(os.getpid())


def record(repo: Repo, subjects: Iterable[Subject]) -> Off | None:
    """Create each stamp with the modification time of the run's marker."""

    def create(stamps: list[Path]) -> None:
        started = os.stat(marker_path(repo)).st_mtime_ns
        for stamp in stamps:
            os.makedirs(stamp.parent, exist_ok=True)
            stamp.touch()
            os.utime(stamp, ns=(started, started))

    return change_stamps(repo, subjects, create)


def before_run(
    repo: Repo, env: Mapping[str, str], policy: Policy, subjects: Iterable[Subject]
) -> Policy:
    """Forget each subject's stamp, so a run that fails or dies leaves none behind.

    Returns the policy, or Off where a stamp cannot be removed.
    """
    match policy:
        case Honor() | Force():
            return forget(repo, subjects) or policy
        case Narrowed() | Off():
            return policy


@contextmanager
def run_marker(repo: Repo, policy: Policy) -> Iterator[None]:
    """Hold a file whose modification time is the run's start, which each recorded stamp takes."""
    match policy:
        case Honor() | Force():
            marker = marker_path(repo)
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.touch()
            try:
                yield
            finally:
                marker.unlink(missing_ok=True)
        case Narrowed() | Off():
            yield


def verdict(task: Task, code: int, ended: Sequence[TestEnded]) -> Verdict:
    """Which of a finished task's subjects passed whole and which failed."""
    match task.kind:
        case "bats" | "mod":
            everything = frozenset(task.subjects)
            return (
                Verdict(everything, frozenset()) if code == 0 else Verdict(frozenset(), everything)
            )
        case "pytest":
            return pytest_verdict(task.subjects, code, ended)
        case _:
            return Verdict(frozenset(), frozenset())


def pytest_verdict(subjects: Iterable[Subject], code: int, ended: Iterable[TestEnded]) -> Verdict:
    """Exit codes 0 and 1 mean the run reached every test; any other leaves nothing proven passed."""
    outcomes: dict[str, set[str]] = {}
    for event in ended:
        outcomes.setdefault(event.file, set()).add(event.outcome)
    files = [subject for subject in subjects if isinstance(subject, TestFile)]
    failed = frozenset(file for file in files if "fail" in outcomes.get(file.path, ()))
    if code not in (0, 1):
        return Verdict(frozenset(), failed)
    passed = frozenset(
        file for file in files if "pass" in outcomes.get(file.path, ()) and file not in failed
    )
    return Verdict(passed, failed)


def settle(repo: Repo, env: Mapping[str, str], policy: Policy, outcome: Verdict) -> Policy:
    """Record a finished task's passes, or under a narrowed run forget its failures.

    Returns the policy, or Off where a stamp cannot be written or removed.
    """
    match policy:
        case Honor() | Force():
            return record(repo, outcome.passed) or policy
        case Narrowed():
            return forget(repo, outcome.failed) or policy
        case Off():
            return policy
