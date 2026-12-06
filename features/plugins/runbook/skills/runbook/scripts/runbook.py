"""Create a run book, copy its plan to the plan-mode file, and report who works it.

    uv run --python 3.15 --no-project runbook.py init --home TEMPLATE --data DIR --plan-name SLUG [--cwd DIR] [--form lean|brief] [--file NAME.md]...
    uv run --python 3.15 --no-project runbook.py init --parent RUNBOOK --plan-name SLUG [--form lean|brief] [--file NAME.md]...
    uv run --python 3.15 --no-project runbook.py publish --runbook DIR --to FILE
    uv run --python 3.15 --no-project runbook.py check --runbook DIR --to FILE
    uv run --python 3.15 --no-project runbook.py status --runbook DIR

`init --parent` creates RUNBOOK/subplans/SLUG.runbook, nesting to any depth, and
reads neither --home, --data, nor --cwd. `status` also lists each nested run
book under "subplans", each with its own "subplans".

Each command prints one JSON object on stdout. A usage error exits 2 with one
line on stderr; `check` exits 1 where the files differ or either is missing,
and `status` exits 1 where plan.md is missing. A template or header file under
the skill's assets directory that lacks its fence, or a path that cannot be
written, exits 3 with one line on stderr.
Runs on Python 3.14 and later with the standard library alone.
"""

import argparse
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

DEFAULT_HOME = "{data}/runbooks/{project}/{plan}.runbook"
UNFILLED_HOME = "${user_config."
UNFILLED_DATA = "${CLAUDE_PLUGIN_DATA}"
TOKENS = ("data", "home", "project", "branch", "repo", "plan")
PLAN_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
TOKEN = re.compile(r"\{([^{}]*)\}")
WORKER_FILES = ("lane-*.md", "unit-*.md", "agent-*.md")
ASSETS = Path(__file__).resolve().parent.parent / "assets"
PLAN_FILE = "plan.md"
SUBPLANS = "subplans"
RUNBOOK_SUFFIX = ".runbook"
PLAN_FENCE = "````"
FILE_FENCE = "```"


class UsageError(Exception):
    """A wrong argument; the message names it and the fix, and the exit status is 2."""

    status = 2


class WriteError(Exception):
    """A file the script could not read or write; the exit status is 3."""

    status = 3


def usage(message: str) -> NoReturn:
    raise UsageError(message)


def failure(message: str) -> NoReturn:
    raise WriteError(message)


class OneLineParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        usage(message.replace("\n", " "))


@functools.cache
def git_output(cwd: Path, *args: str) -> str | None:
    """Return git's stdout for `git -C cwd args`, or None where it fails or git is missing."""
    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def common_dir_holder(cwd: Path) -> Path | None:
    """Return the directory that holds the git common directory of cwd, or None outside git."""
    common = git_output(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common).parent if common else None


def project_name(cwd: Path) -> str:
    holder = common_dir_holder(cwd)
    name = (holder or cwd).name
    return "-" + name[1:] if name.startswith(".") else name


def token_value(token: str, *, data: str, plan: str, cwd: Path) -> str:
    if token == "data":
        if not data or UNFILLED_DATA in data:
            usage(
                "--data: the template uses {data} but --data is empty or unfilled; "
                "pass the plugin's data directory"
            )
        return data
    if token == "home":
        return str(Path.home())
    if token == "project":
        return project_name(cwd)
    if token == "branch":
        return git_output(cwd, "branch", "--show-current") or ""
    if token == "repo":
        holder = common_dir_holder(cwd)
        if holder is None:
            usage(
                "--home: the template uses {repo} but --cwd is outside a git repository; "
                "drop {repo} or pass a --cwd inside one"
            )
        return str(holder)
    return plan


def resolve_home(template: str, *, data: str, plan: str, cwd: Path) -> Path:
    """Resolve the home template to the run book's absolute directory."""
    if not template.strip() or UNFILLED_HOME in template:
        template = DEFAULT_HOME
    check_plan_name(plan)
    for token in TOKEN.findall(template):
        if token not in TOKENS:
            usage(
                f"--home: unknown token {{{token}}}; use only {', '.join(f'{{{t}}}' for t in TOKENS)}"
            )
    if template == "~" or template.startswith("~/"):
        template = str(Path.home()) + template[1:]
    segments = []
    for segment in template.split("/"):
        resolved = TOKEN.sub(
            lambda m: token_value(m.group(1), data=data, plan=plan, cwd=cwd), segment
        )
        if segment and not resolved and TOKEN.search(segment):
            continue
        segments.append(resolved)
    result = "/".join(segments)
    if not Path(result).is_absolute():
        usage(
            f"--home: {result!r} is not an absolute path; start the template with /, ~, or {{data}}"
        )
    return Path(result)


def fenced_block(path: Path, fence: str) -> str:
    """Return the content of the first block opened by `fence` followed by markdown."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        failure(f"{path}: cannot read ({error.strerror}); restore the assets file")
    rows = [line.rstrip() for line in lines]
    opening = f"{fence}markdown"
    try:
        start = rows.index(opening)
        end = rows.index(fence, start + 1)
    except ValueError:
        failure(
            f"{path}: no block opened by {opening} and closed by {fence}; restore the assets file"
        )
    return "".join(f"{line}\n" for line in lines[start + 1 : end])


def write_new(path: Path, content: bytes, created: list[str], kept: list[str]) -> None:
    """Write path where it is absent, and record it under created, else under kept."""
    try:
        with path.open("xb") as handle:
            handle.write(content)
    except FileExistsError:
        kept.append(str(path))
    except OSError as error:
        failure(f"{path}: cannot write ({error.strerror}); check the directory")
    else:
        created.append(str(path))


def make_directory(path: Path, created: list[str], kept: list[str]) -> None:
    existed = path.is_dir()
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        usage(f"--home: {path} cannot be created ({error.strerror}); choose a writable location")
    (kept if existed else created).append(str(path))


def check_file_name(name: str) -> None:
    if "/" in name or not name.endswith(".md") or name == ".md":
        usage(f"--file: {name!r} must be a bare file name ending in .md")


def check_plan_name(name: str) -> None:
    if not PLAN_NAME.fullmatch(name):
        usage(f"--plan-name: {name!r} does not match [a-z0-9][a-z0-9-]*; pass a lowercase slug")


def unique_file_names(files: list[str]) -> list[str]:
    names = list(dict.fromkeys(files))
    for name in names:
        check_file_name(name)
    return names


def absolute(path: str) -> Path:
    return Path(os.path.abspath(path))


def subplan_path(parent: Path, slug: str) -> Path:
    return parent / SUBPLANS / f"{slug}{RUNBOOK_SUFFIX}"


def subplan_dirs(runbook: Path) -> list[Path]:
    return [
        child for child in sorted((runbook / SUBPLANS).glob(f"*{RUNBOOK_SUFFIX}")) if child.is_dir()
    ]


def command_init(args: argparse.Namespace) -> int:
    if args.parent is not None:
        return command_init_parent(args)
    cwd = absolute(args.cwd or os.getcwd())
    if not cwd.is_dir():
        usage(f"--cwd: {cwd} is not a directory; pass an existing directory")
    if args.home is None or args.data is None:
        usage("--home and --data: both are required unless --parent is given")
    names = unique_file_names(args.file)
    runbook = resolve_home(args.home, data=args.data, plan=args.plan_name, cwd=cwd)
    create_run_book(runbook, args.form, names)
    return 0


def command_init_parent(args: argparse.Namespace) -> int:
    for option in ("home", "data", "cwd"):
        if getattr(args, option) is not None:
            usage(f"--{option}: not read with --parent; drop it")
    parent = absolute(args.parent)
    if not parent.is_dir():
        usage(f"--parent: {parent} is not an existing directory; pass a run book directory")
    check_plan_name(args.plan_name)
    names = unique_file_names(args.file)
    create_run_book(subplan_path(parent, args.plan_name), args.form, names)
    return 0


def create_run_book(runbook: Path, form: str | None, names: list[str]) -> None:
    plan_text = fenced_block(ASSETS / f"plan-{form}.md", PLAN_FENCE) if form else None
    header = fenced_block(ASSETS / "run-book-file.md", FILE_FENCE).encode() if names else b""
    artifacts = runbook / "artifacts"
    logs = runbook / "logs"

    created: list[str] = []
    kept: list[str] = []
    for directory in (runbook, artifacts, logs):
        make_directory(directory, created, kept)
    if plan_text is not None:
        write_new(runbook / PLAN_FILE, plan_text.encode(), created, kept)
    for name in names:
        write_new(runbook / name, header, created, kept)
    emit(
        {
            "runbook": str(runbook),
            "plan": str(runbook / PLAN_FILE),
            "artifacts": str(artifacts),
            "logs": str(logs),
            "created": created,
            "kept": kept,
        }
    )


def emit(report: dict[str, object]) -> None:
    print(json.dumps(report))


def comparison(runbook: Path, target: Path, plan_bytes: bytes | None) -> dict[str, object]:
    identical = plan_bytes is not None and target.is_file() and plan_bytes == target.read_bytes()
    return {
        "plan": str(runbook / PLAN_FILE),
        "published": str(target),
        "sha256": hashlib.sha256(plan_bytes).hexdigest() if plan_bytes is not None else None,
        "identical": identical,
    }


def command_publish(args: argparse.Namespace) -> int:
    runbook = absolute(args.runbook)
    target = absolute(args.to)
    plan = runbook / PLAN_FILE
    if not plan.is_file():
        usage(f"--runbook: {plan} does not exist; run init --form first")
    content = plan.read_bytes()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    except OSError as error:
        failure(f"{target}: cannot write ({error.strerror}); check --to")
    emit(comparison(runbook, target, content))
    return 0


def command_check(args: argparse.Namespace) -> int:
    runbook = absolute(args.runbook)
    plan = runbook / PLAN_FILE
    report = comparison(runbook, absolute(args.to), plan.read_bytes() if plan.is_file() else None)
    emit(report)
    return 0 if report["identical"] else 1


def run_book_status(runbook: Path) -> dict[str, object]:
    plan = runbook / PLAN_FILE
    workers = sorted(
        str(path) for pattern in WORKER_FILES for path in runbook.glob(pattern) if path.is_file()
    )
    return {
        "runbook": str(runbook),
        "plan": str(plan) if plan.is_file() else None,
        "worker_files": workers,
        "worked_by": "coordinator" if workers else "session",
        "subplans": [run_book_status(child) for child in subplan_dirs(runbook)],
    }


def command_status(args: argparse.Namespace) -> int:
    report = run_book_status(absolute(args.runbook))
    emit(report)
    return 0 if report["plan"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = OneLineParser(prog="runbook.py", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=OneLineParser)

    init = commands.add_parser("init", allow_abbrev=False)
    init.add_argument("--home")
    init.add_argument("--data")
    init.add_argument("--parent")
    init.add_argument("--plan-name", required=True)
    init.add_argument("--cwd")
    init.add_argument("--form", choices=("lean", "brief"))
    init.add_argument("--file", action="append", default=[])
    init.set_defaults(run=command_init)

    for name, run in (("publish", command_publish), ("check", command_check)):
        command = commands.add_parser(name, allow_abbrev=False)
        command.add_argument("--runbook", required=True)
        command.add_argument("--to", required=True)
        command.set_defaults(run=run)

    status = commands.add_parser("status", allow_abbrev=False)
    status.add_argument("--runbook", required=True)
    status.set_defaults(run=command_status)
    return parser


def main(argv: list[str]) -> int:
    try:
        args = build_parser().parse_args(argv)
        return args.run(args)
    except (UsageError, WriteError) as error:
        print(f"runbook.py: {error}", file=sys.stderr)
        return error.status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
