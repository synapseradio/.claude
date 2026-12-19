"""A run book's state file, its lock and views, and the init, status, and adopt commands.

`state.json` holds every structured fact about a run book. Only this CLI writes it,
under `.state.lock`, and each write regenerates `artifacts/readiness.md` and
`logs/coordinator-log.md` as Markdown views of it.
"""

import argparse
import contextlib
import fcntl
import functools
import hashlib
import json
import os
import re
import sys
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, NoReturn

EXIT_OK, EXIT_NO, EXIT_USAGE, EXIT_PATH, EXIT_STATE = 0, 1, 2, 3, 4

PROG = "runbook.py"
SCHEMA = 1
STATE_FILE = "state.json"
LOCK_FILE = ".state.lock"
LOCK_SECONDS = 10
READINESS = "artifacts/readiness.md"
LOG = "logs/coordinator-log.md"
PLAN_FILE = "plan.md"
SUBPLANS = "subplans"
RUNBOOK_SUFFIX = ".runbook"
WORKER_FILES = ("lane-*.md", "unit-*.md", "agent-*.md")
WORKER_KINDS = {"lane-": "lane", "unit-": "unit", "agent-": "researcher"}
PASSES = ("align", "size", "gather", "settle", "ask", "write", "verify", "exit")
ASSETS = Path(__file__).resolve().parent.parent.parent / "assets"
REFERENCES = ASSETS.parent / "references"
PLAN_FENCE = "````"
FILE_FENCE = "```"

DEFAULT_HOME = "{data}/runbooks/{project}/{plan}.runbook"
UNFILLED_HOME = "${user_config."
UNFILLED_DATA = "${CLAUDE_PLUGIN_DATA}"
TOKENS = ("data", "home", "project", "branch", "repo", "plan")
PLAN_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
TOKEN = re.compile(r"\{([^{}]*)\}")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")

# The heading of the Run line template for (in a subplan, worked by).
RUN_ARMS = {
    (False, "coordinator"): "Run line, worked by a coordinator",
    (False, "session"): "Run line, worked by the session",
    (True, "coordinator"): "Run line, in a subplan worked by a coordinator",
    (True, "session"): "Run line, in a subplan worked by one agent",
}

Handler = Callable[[argparse.Namespace], int]


class StateMissing(Exception):
    """A run book whose state.json is absent, unreadable, or of a newer schema."""


def fail(code: int, message: str) -> NoReturn:
    print(f"{PROG}: {message}", file=sys.stderr)
    raise SystemExit(code)


def emit(payload: dict, text: str = "") -> None:
    print(json.dumps(payload))
    if text:
        print()
        print(text, end="" if text.endswith("\n") else "\n")


class OneLineParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        fail(EXIT_USAGE, message.replace("\n", " "))


def command(commands: argparse._SubParsersAction, name: str, help: str) -> argparse.ArgumentParser:
    """Add a subcommand parser that refuses abbreviated flags."""
    return commands.add_parser(name, help=help, description=help, allow_abbrev=False)


def runbook_flag(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--runbook", required=True, help="the run book directory")


class Refusal(Exception):
    """A verdict of no: the payload is printed as line 1 and the exit code is 1."""

    def __init__(self, payload: dict) -> None:
        super().__init__(payload)
        self.payload = payload


def verdict(handler: Handler) -> Handler:
    """Turn a Refusal raised by a handler into its JSON and exit 1."""

    def wrapped(args: argparse.Namespace) -> int:
        try:
            return handler(args)
        except Refusal as refusal:
            emit(refusal.payload)
            return EXIT_NO

    return wrapped


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str | None:
    try:
        return sha256_hex(path.read_bytes())
    except OSError:
        return None


def absolute(path: str) -> Path:
    return Path(os.path.abspath(path))


def load(runbook: Path) -> dict:
    path = runbook / STATE_FILE
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        message = f"{path}: missing or unreadable"
        raise StateMissing(message) from error
    if not isinstance(state, dict) or state.get("schema") != SCHEMA:
        message = f"{path}: schema is not {SCHEMA}"
        raise StateMissing(message)
    return state


def load_or_none(runbook: Path) -> dict | None:
    """The run book's state, or None where state.json is absent, unreadable, or of another schema."""
    try:
        return load(runbook)
    except StateMissing:
        return None


def load_if_present(runbook: Path) -> dict | None:
    """The run book's state, or None for a legacy run book with no state.json."""
    if not (runbook / STATE_FILE).exists():
        return None
    return load(runbook)


@contextlib.contextmanager
def lock(runbook: Path) -> Iterator[None]:
    try:
        handle = (runbook / LOCK_FILE).open("a")
    except OSError as error:
        fail(EXIT_PATH, f"{runbook / LOCK_FILE}: cannot open ({error.strerror}); check --runbook")
    with handle:
        deadline = time.monotonic() + LOCK_SECONDS
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    fail(
                        EXIT_PATH,
                        f"{runbook / LOCK_FILE}: lock not taken in {LOCK_SECONDS} s; "
                        "wait for the other runbook command and run again",
                    )
                time.sleep(0.05)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


@contextlib.contextmanager
def update(runbook: Path) -> Iterator[dict]:
    with lock(runbook):
        state = load(runbook)
        yield state
        write(runbook, state)


def write(runbook: Path, state: dict) -> None:
    """Write both views, then state.json with their digests, each by rename."""
    readiness = render_readiness(state).encode()
    log = render_log(state).encode()
    replace(runbook / READINESS, readiness)
    replace(runbook / LOG, log)
    state["views"] = {
        "readiness_sha256": sha256_hex(readiness),
        "log_sha256": sha256_hex(log),
    }
    replace(runbook / STATE_FILE, (json.dumps(state, indent=2) + "\n").encode())


def replace(path: Path, content: bytes) -> None:
    import tempfile

    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        os.replace(temporary, path)
    except OSError as error:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        fail(EXIT_PATH, f"{path}: cannot write ({error.strerror}); check the run book directory")


def decoded(data: bytes, source: object) -> str:
    """The text of `data`; exit 3 naming `source` where it is not UTF-8."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as error:
        fail(EXIT_PATH, f"{source}: not UTF-8 text at byte {error.start}; give a UTF-8 file")


def fields(record: dict, skip: tuple[str, ...]) -> str:
    return " | ".join(
        f"{key}: {json.dumps(value) if isinstance(value, (list, dict)) else value}"
        for key, value in record.items()
        if key not in skip
    )


def render_readiness(state: dict) -> str:
    planning = state["planning"]
    if planning["stage"] == "planning":
        head = f"- pass: {planning['pass']} | waits: {fields(planning['waits'], ())}"
    else:
        head = f"- stage: {fields(planning, ('stage',))}"
    lines = ["# Readiness", "", "Generated from state.json; edits here are overwritten.", "", head]
    lines += [
        f"- {line['kind']} {line['id']}: {fields(line, ('kind', 'id'))}"
        for line in state["readiness"]
    ]
    lines += [f"- file: {fields(entry, ())}" for entry in state["files"]]
    lines += [f"- subplan: {fields(entry, ())}" for entry in state["subplans"]]
    return "\n".join(lines) + "\n"


def render_log(state: dict) -> str:
    lines = ["# Coordinator log", "", "Generated from state.json; edits here are overwritten.", ""]
    lines += [
        f"- {event['at']} {event['by']} {event['kind']}: {fields(event, ('at', 'by', 'kind'))}"
        for event in state["events"]
    ]
    return "\n".join(lines) + "\n"


def of(state: dict, kind: str, status: str | None = None) -> list[dict]:
    return [
        line
        for line in state["readiness"]
        if line["kind"] == kind and (status is None or line.get("status") == status)
    ]


def subplan_names(state: dict) -> set[str]:
    return {entry["name"] for entry in state["subplans"]}


def worker_units(state: dict) -> list[dict]:
    """The unit records a worker carries out: each one that stands for no subplan."""
    subplans = subplan_names(state)
    return [line for line in of(state, "unit") if line["id"] not in subplans]


def worked_by(state: dict) -> Literal["session", "coordinator", "undecided"]:
    subplans = subplan_names(state)
    units = len(worker_units(state))
    count = units + len(subplans)
    if count == 0:
        return "undecided"
    return "session" if units == 1 and not subplans else "coordinator"


def worker_files(runbook: Path) -> list[Path]:
    return sorted(p for pattern in WORKER_FILES for p in runbook.glob(pattern) if p.is_file())


def legacy_worked_by(runbook: Path) -> str:
    return "coordinator" if worker_files(runbook) else "session"


def plan_form(who: str, has_subplans: bool) -> str:
    return "lean" if who == "session" and not has_subplans else "brief"


def overlap(mine: str, theirs: str) -> bool:
    """Whether two owned entries, `path` or `path#region`, share a path and region."""
    path, _, region = mine.partition("#")
    other_path, _, other_region = theirs.partition("#")
    return path == other_path and not (region and other_region and region != other_region)


def subplan_entry(parent_state: dict, name: str, runbook: Path) -> dict:
    """The parent's record of the subplan `name`, added as out where it has none."""
    entry = next((e for e in parent_state["subplans"] if e["name"] == name), None)
    if entry is None:
        entry = {"name": name, "runbook": str(runbook), "status": "out"}
        parent_state["subplans"].append(entry)
    return entry


def enter_pass(state: dict, target: str, waits: dict | None = None) -> None:
    """Move planning to the pass `target` and log the move from the pass or stage it leaves."""
    planning = state["planning"]
    start = planning["pass"] if planning["stage"] == "planning" else planning["stage"]
    at = now()
    state["planning"] = {
        "stage": "planning",
        "pass": target,
        "waits": {"on": "nothing"} if waits is None else waits,
        "since": at,
    }
    state["events"].append({"at": at, "by": "runbook", "kind": "pass", "from": start, "to": target})


@functools.cache
def git_output(cwd: Path, *args: str) -> str | None:
    """Return git's stdout for `git -C cwd args`, or None where it fails or git is missing."""
    import subprocess

    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False
        )
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def common_dir_holder(cwd: Path) -> Path | None:
    common = git_output(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common).parent if common else None


def repo_info(cwd: Path) -> dict | None:
    root = git_output(cwd, "rev-parse", "--show-toplevel")
    head = git_output(cwd, "rev-parse", "HEAD")
    holder = common_dir_holder(cwd)
    if not root or not head or holder is None:
        return None
    return {
        "root": root,
        "primary": str(holder),
        "trunk": git_output(cwd, "branch", "--show-current") or "",
        "base_sha": head,
    }


def repositories(state: dict) -> list[dict]:
    """Each repository the run book records, the one it was created in first."""
    return [repo for repo in (state["repo"], *state.get("other_repos", [])) if repo]


def record_repository(state: dict, start: Path) -> None:
    """Record the repository holding `start`; another checkout of a recorded one adds nothing."""
    found = repo_info(start)
    if found is None:
        return
    known = next((r for r in repositories(state) if r["primary"] == found["primary"]), None)
    if known is not None:
        if known["root"] == found["root"]:
            known.update(found)
    elif state["repo"] is None:
        state["repo"] = found
    else:
        state.setdefault("other_repos", []).append(found)


def project_name(cwd: Path) -> str:
    holder = common_dir_holder(cwd)
    name = (holder or cwd).name
    return "-" + name[1:] if name.startswith(".") else name


def token_value(token: str, *, data: str, plan: str, cwd: Path) -> str:
    if token == "data":
        if not data or UNFILLED_DATA in data:
            fail(
                EXIT_USAGE,
                "--data: the template uses {data} but --data is empty or unfilled; "
                "pass the plugin's data directory",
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
            fail(
                EXIT_USAGE,
                "--home: the template uses {repo} but --cwd is outside a git repository; "
                "drop {repo} or pass a --cwd inside one",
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
            known = ", ".join(f"{{{t}}}" for t in TOKENS)
            fail(EXIT_USAGE, f"--home: unknown token {{{token}}}; use only {known}")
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
        fail(
            EXIT_USAGE,
            f"--home: {result!r} is not an absolute path; start the template with /, ~, or {{data}}",
        )
    return Path(result)


def fenced_block(path: Path, fence: str) -> str:
    """Return the content of the first block opened by `fence` followed by markdown."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        fail(EXIT_PATH, f"{path}: cannot read ({error.strerror}); restore the assets file")
    rows = [line.rstrip() for line in lines]
    opening = f"{fence}markdown"
    try:
        start = rows.index(opening)
        end = rows.index(fence, start + 1)
    except ValueError:
        fail(
            EXIT_PATH,
            f"{path}: no block opened by {opening} and closed by {fence}; restore the assets file",
        )
    return "".join(f"{line}\n" for line in lines[start + 1 : end])


def write_new(path: Path, content: bytes, created: list[str], kept: list[str]) -> None:
    try:
        with path.open("xb") as handle:
            handle.write(content)
    except FileExistsError:
        kept.append(str(path))
    except OSError as error:
        fail(EXIT_PATH, f"{path}: cannot write ({error.strerror}); check the directory")
    else:
        created.append(str(path))


def make_directory(path: Path, created: list[str], kept: list[str]) -> None:
    existed = path.is_dir()
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        fail(
            EXIT_USAGE,
            f"--home: {path} cannot be created ({error.strerror}); choose a writable location",
        )
    (kept if existed else created).append(str(path))


def check_plan_name(name: str) -> None:
    if not PLAN_NAME.fullmatch(name):
        fail(
            EXIT_USAGE,
            f"--plan-name: {name!r} does not match [a-z0-9][a-z0-9-]*; pass a lowercase slug",
        )


def unique_file_names(files: list[str]) -> list[str]:
    names = list(dict.fromkeys(files))
    for name in names:
        if "/" in name or not name.endswith(".md") or name == ".md":
            fail(EXIT_USAGE, f"--file: {name!r} must be a bare file name ending in .md")
    return names


def subplan_path(parent: Path, slug: str) -> Path:
    return parent / SUBPLANS / f"{slug}{RUNBOOK_SUFFIX}"


def subplan_dirs(runbook: Path) -> list[Path]:
    return [
        child for child in sorted((runbook / SUBPLANS).glob(f"*{RUNBOOK_SUFFIX}")) if child.is_dir()
    ]


def worker_kind(name: str) -> str:
    return next(kind for prefix, kind in WORKER_KINDS.items() if name.startswith(prefix))


def new_state(runbook: Path, plan_name: str, parent: Path | None, repo: dict | None) -> dict:
    return {
        "schema": SCHEMA,
        "runbook": str(runbook),
        "plan_name": plan_name,
        "parent": str(parent) if parent else None,
        "repo": repo,
        "planning": {
            "stage": "planning",
            "pass": "align",
            "waits": {"on": "nothing"},
            "since": now(),
        },
        "readiness": [],
        "waves": None,
        "files": [],
        "artifacts": [{"path": READINESS, "kind": "design", "writer": "runbook"}],
        "subplans": [],
        "run": {"state": "not_approved"},
        "landings": [],
        "events": [],
        "views": {"readiness_sha256": None, "log_sha256": None},
        "adopted_from": None,
    }


def command_init(args: argparse.Namespace) -> int:
    if args.parent is not None:
        return command_init_parent(args)
    cwd = absolute(args.cwd or os.getcwd())
    if not cwd.is_dir():
        fail(EXIT_USAGE, f"--cwd: {cwd} is not a directory; pass an existing directory")
    if args.home is None or args.data is None:
        fail(EXIT_USAGE, "--home and --data: both are required unless --parent is given")
    names = unique_file_names(args.file)
    runbook = resolve_home(args.home, data=args.data, plan=args.plan_name, cwd=cwd)
    emit(create_run_book(runbook, args, names, parent=None, repo=repo_info(cwd)))
    return EXIT_OK


def command_init_parent(args: argparse.Namespace) -> int:
    for option in ("home", "data", "cwd"):
        if getattr(args, option) is not None:
            fail(EXIT_USAGE, f"--{option}: not read with --parent; drop it")
    parent = absolute(args.parent)
    if not parent.is_dir():
        fail(
            EXIT_USAGE,
            f"--parent: {parent} is not an existing directory; pass a run book directory",
        )
    check_plan_name(args.plan_name)
    names = unique_file_names(args.file)
    parent_state = load(parent)
    child = subplan_path(parent, args.plan_name)
    report = create_run_book(child, args, names, parent=parent, repo=parent_state["repo"])
    with update(parent) as state:
        subplan_entry(state, args.plan_name, child)
    emit({**report, "parent": str(parent)})
    return EXIT_OK


def create_run_book(
    runbook: Path,
    args: argparse.Namespace,
    names: list[str],
    *,
    parent: Path | None,
    repo: dict | None,
) -> dict:
    form = args.form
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

    views = [runbook / READINESS, runbook / LOG]
    state_path = runbook / STATE_FILE
    if state_path.exists() or (runbook / READINESS).exists():
        kept += [str(path) for path in (state_path, *views) if path.exists()]
    else:
        state = new_state(runbook, args.plan_name, parent, repo)
        with lock(runbook):
            write(runbook, state)
        created += [str(path) for path in (state_path, *views)]
    return {
        "runbook": str(runbook),
        "plan": str(runbook / PLAN_FILE),
        "state": str(state_path),
        "readiness": str(runbook / READINESS),
        "artifacts": str(artifacts),
        "logs": str(logs),
        "created": created,
        "kept": kept,
    }


def run_book_status(runbook: Path) -> dict:
    plan = runbook / PLAN_FILE
    workers = sorted(str(path) for path in worker_files(runbook))
    state = load_or_none(runbook)
    if state is None:
        who = legacy_worked_by(runbook)
        source = "worker files"
        planning: dict = {}
        run = None
        design = [str(runbook / READINESS)] if (runbook / READINESS).is_file() else []
        views_edited: list[str] = []
        has_subplans = bool(subplan_dirs(runbook))
    else:
        who = worked_by(state)
        source = "unit records"
        planning = state["planning"]
        run = state["run"]
        design = [
            str(runbook / entry["path"])
            for entry in state["artifacts"]
            if entry["kind"] == "design"
        ]
        views_edited = [
            str(runbook / rel)
            for rel, key in ((READINESS, "readiness_sha256"), (LOG, "log_sha256"))
            if file_sha256(runbook / rel) != state["views"][key]
        ]
        has_subplans = bool(state["subplans"])
    published = planning.get("stage") == "published"
    others = sorted(
        str(path)
        for path in (runbook / "artifacts").rglob("*")
        if path.is_file() and str(path) not in design
    )
    return {
        "runbook": str(runbook),
        "plan": str(plan) if plan.is_file() else None,
        "stage": planning.get("stage"),
        "pass": planning.get("pass"),
        "waits": planning.get("waits"),
        "worked_by": who,
        "worked_by_source": source,
        "form": plan_form(who, has_subplans),
        "published_current": file_sha256(plan) == planning["sha256"] if published else None,
        "run": run,
        "worker_files": workers,
        "design_artifacts": design,
        "other_artifacts": others,
        "views_edited": views_edited,
        "subplans": [run_book_status(child) for child in subplan_dirs(runbook)],
    }


def command_status(args: argparse.Namespace) -> int:
    report = run_book_status(absolute(args.runbook))
    emit(report)
    return EXIT_OK if report["plan"] else EXIT_NO


def split_fields(line: str) -> list[str]:
    return [part.strip() for part in line.split("|")]


def keyed(parts: list[str]) -> dict[str, str]:
    result = {}
    for part in parts:
        key, sep, value = part.partition(":")
        if sep:
            result[key.strip()] = value.strip()
    return result


def items(value: str) -> list[str]:
    """The comma-separated items of `value`; a comma inside parentheses separates nothing."""
    parts = [part.strip() for part in re.split(r",(?![^()]*\))", value)]
    return [part for part in parts if part and part != "none"]


def waits_of(value: str) -> list[dict]:
    waits = []
    for item in items(value):
        unit, _, needs = item.partition(" (")
        waits.append({"unit": unit.strip(), "needs": needs.rstrip(")").strip()})
    return waits


def adopt_state(runbook: Path, text: str) -> tuple[dict, dict, int]:
    """Build a state from a legacy run book's tree and readiness text."""
    state = new_state(runbook, runbook.name.removesuffix(RUNBOOK_SUFFIX), None, None)
    pass_line = None
    file_readers: dict[str, str] = {}
    unparsed = 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("- ") or ":" not in line:
            continue
        kind, _, rest = line[2:].partition(":")
        parts = split_fields(rest)
        if kind == "pass" and pass_line is None:
            pass_line = line
        elif kind == "unit" and parts[0]:
            named = keyed(parts[1:])
            state["readiness"].append(
                {
                    "kind": "unit",
                    "id": parts[0],
                    "changes": parts[1] if len(parts) > 1 and ":" not in parts[1] else "",
                    "owns": items(named.get("owns", "")),
                    "provides": items(named.get("provides", "")),
                    "consumes": items(named.get("consumes", "")),
                    "waits": waits_of(named.get("waits", "")),
                }
            )
        elif kind == "contract" and parts[0]:
            status = parts[1] if len(parts) > 1 and parts[1] in ("fixed", "open") else "open"
            boundary = " | ".join(parts[2:])
            state["readiness"].append(
                {"kind": "contract", "id": parts[0], "status": status, "boundary": boundary}
            )
        elif kind == "file" and parts[0]:
            file_readers[parts[0]] = keyed(parts[1:]).get("reader", "")
        elif kind == "subplan":
            continue
        else:
            unparsed += 1
            state["readiness"].append(
                {
                    "kind": "known",
                    "id": f"known-{unparsed}",
                    "text": line[2:],
                    "source": "adopted",
                    "read_on": now()[:10],
                }
            )
    for pattern in WORKER_FILES:
        for path in sorted(runbook.glob(pattern)):
            state["files"].append(
                {
                    "name": path.name,
                    "kind": worker_kind(path.name),
                    "reader": file_readers.get(path.name, ""),
                    "units": [],
                }
            )
    for child in subplan_dirs(runbook):
        state["subplans"].append(
            {
                "name": child.name.removesuffix(RUNBOOK_SUFFIX),
                "runbook": str(child),
                "status": "out",
            }
        )
    passed = pass_line.removeprefix("- pass:").split("|")[0].strip() if pass_line else ""
    pass_ = "verify" if (runbook / PLAN_FILE).is_file() else passed if passed in PASSES else "align"
    state["planning"]["pass"] = pass_
    state["adopted_from"] = {"pass_line": pass_line} if pass_line else None
    state["views"] = {
        "readiness_sha256": file_sha256(runbook / READINESS),
        "log_sha256": file_sha256(runbook / LOG),
    }
    parsed = {
        "pass": pass_,
        "units": len(of(state, "unit")),
        "contracts": len(of(state, "contract")),
        "files": len(state["files"]),
        "subplans": len(state["subplans"]),
    }
    return state, parsed, unparsed


def command_adopt(args: argparse.Namespace) -> int:
    import tempfile

    runbook = absolute(args.runbook)
    if not runbook.is_dir():
        fail(EXIT_PATH, f"--runbook: {runbook} is not a directory; pass a run book directory")
    state_path = runbook / STATE_FILE
    if state_path.exists():
        emit({"state": str(state_path), "adopted": False, "reason": "state.json exists"})
        return EXIT_NO
    readiness = runbook / READINESS
    try:
        text = readiness.read_text(encoding="utf-8") if readiness.is_file() else ""
    except (OSError, UnicodeDecodeError) as error:
        fail(EXIT_PATH, f"{readiness}: cannot read ({error}); check the run book")
    state, parsed, unparsed = adopt_state(runbook, text)
    if not readiness.is_file():
        state["artifacts"] = []
    content = (json.dumps(state, indent=2) + "\n").encode()
    try:
        with tempfile.NamedTemporaryFile(dir=runbook, delete=False) as handle:
            handle.write(content)
        try:
            os.link(handle.name, state_path)
        finally:
            os.unlink(handle.name)
    except FileExistsError:
        emit({"state": str(state_path), "adopted": False, "reason": "state.json exists"})
        return EXIT_NO
    except OSError as error:
        fail(EXIT_PATH, f"{state_path}: cannot write ({error.strerror}); check the run book")
    emit({"state": str(state_path), "parsed": parsed, "unparsed_lines": unparsed})
    return EXIT_OK


def register(commands: argparse._SubParsersAction) -> None:
    init = command(commands, "init", "create a run book, or a nested one under --parent")
    init.add_argument("--plan-name", required=True, help="the plan's slug, [a-z0-9][a-z0-9-]*")
    init.add_argument("--home", help="the home template, with {data}, {project}, {plan} tokens")
    init.add_argument("--data", help="the plugin's data directory, which {data} stands for")
    init.add_argument("--cwd", help="the directory whose git repository the run book records")
    init.add_argument("--parent", help="a run book to nest this one under, as a subplan")
    init.add_argument("--form", choices=("lean", "brief"), help="write plan.md from this form")
    init.add_argument(
        "--file", action="append", default=[], help="a worker file to create; repeatable"
    )
    init.set_defaults(run=command_init)

    status = command(commands, "status", "report a run book's stage, pass, and who works it")
    runbook_flag(status)
    status.set_defaults(run=command_status)

    adopt = command(commands, "adopt", "add state.json to a run book that has none")
    runbook_flag(adopt)
    adopt.set_defaults(run=command_adopt)
