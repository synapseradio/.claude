"""Plugin references and run-book files: show, read, put, edit, plan new, file new."""

import argparse
import re
import sys
from pathlib import Path
from typing import NoReturn

from runbook_cli import passes, state
from runbook_cli.state import EXIT_OK, EXIT_PATH, EXIT_USAGE, command, emit, fail

SCRIPT = Path(__file__).resolve().parent.parent / "runbook.py"
CLI_PREFIX = f"uv run --python 3.15 --no-project {SCRIPT}"

PLAN_PASSES = ("settle", "ask", "write")
PROTECTED = frozenset({state.STATE_FILE, state.LOCK_FILE, state.READINESS, state.LOG})
WORKER_NAME = re.compile(r"(unit|lane|agent)-[A-Za-z0-9._-]*\.md")
HEADING = re.compile(r"(#{1,6})\s+(.*?)\s*#*\s*$")
OPENING_FENCE = re.compile(r"(`{3,}|~{3,})")

OLD_MARK, SPLIT_MARK, NEW_MARK = "<<<<<<< old", "=======", ">>>>>>> new"

RUN_BRACKET = "[the Run line, from the Run line template whose heading fits this run book]"
BODY_HEADINGS = {
    "unit": ("run-book-file", "Unit body"),
    "researcher": ("run-book-file", "Researcher body"),
    "lane": ("lane-block", "Lane file body"),
}


def reference_names() -> dict[str, Path]:
    found: dict[str, Path] = {}
    for directory in (state.REFERENCES, state.ASSETS):
        for path in sorted(directory.glob("*.md")):
            if path.stem in found:
                fail(
                    EXIT_PATH,
                    f"{path.stem}: in both {state.REFERENCES} and {state.ASSETS}; rename one",
                )
            found[path.stem] = path
    return found


def asset(name: str) -> Path:
    names = reference_names()
    if name not in names:
        fail(EXIT_USAGE, f"unknown name {name!r}; the names are: {' '.join(names)}")
    return names[name]


def read_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        fail(EXIT_PATH, f"{path}: cannot read ({error.strerror}); check the path")


def command_show(args: argparse.Namespace) -> int:
    if args.list == (args.name is not None):
        fail(EXIT_USAGE, "give one NAME or --list; run `show --list` for the names")
    if args.list:
        names = list(reference_names())
        emit({"names": names}, "\n".join(names))
        return EXIT_OK
    path = asset(args.name)
    data = read_bytes(path)
    emit({"name": args.name, "path": str(path), "bytes": len(data)}, data.decode("utf-8"))
    return EXIT_OK


def inside(runbook: Path, rel: str) -> Path:
    """Resolve `rel` under the run book; exit 2 where it names a path outside."""
    if Path(rel).is_absolute():
        fail(EXIT_USAGE, f"--file {rel}: give a path relative to the run book")
    root = Path(runbook).resolve()
    target = (root / rel).resolve()
    if not target.is_relative_to(root):
        fail(EXIT_USAGE, f"--file {rel}: leaves the run book; give a path inside it")
    return target


def protected(runbook: Path, target: Path) -> bool:
    """True where the path is a state, lock, or view file of this run book or a nested one."""
    parts = target.relative_to(Path(runbook).resolve()).parts
    while len(parts) > 2 and parts[0] == state.SUBPLANS and parts[1].endswith(state.RUNBOOK_SUFFIX):
        parts = parts[2:]
    return "/".join(parts) in PROTECTED


def writable(runbook: Path, rel: str) -> Path:
    target = inside(runbook, rel)
    if protected(runbook, target):
        fail(EXIT_USAGE, f"--file {rel}: the CLI writes this file; change it through its commands")
    if target.is_dir():
        fail(EXIT_USAGE, f"--file {rel}: a directory; name a file inside it")
    return target


def fence_closes(line: str, opening: str) -> bool:
    stripped = line.strip()
    return bool(stripped) and set(stripped) == {opening[0]} and len(stripped) >= len(opening)


def headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """Return (index, level, text) of each heading outside a fenced block."""
    found = []
    opening = None
    for index, line in enumerate(lines):
        if opening:
            if fence_closes(line, opening):
                opening = None
            continue
        fence = OPENING_FENCE.match(line.lstrip())
        if fence:
            opening = fence.group(1)
            continue
        match = HEADING.fullmatch(line.rstrip())
        if match:
            found.append((index, len(match.group(1)), match.group(2)))
    return found


def section_span(lines: list[str], wanted: str) -> tuple[int, int] | None:
    marked = wanted.startswith("#")
    found = headings(lines)
    for position, (index, level, text) in enumerate(found):
        title = f"{'#' * level} {text}" if marked else text
        if title != wanted.strip():
            continue
        end = next((later for later, lvl, _ in found[position + 1 :] if lvl <= level), None)
        return index, end if end is not None else len(lines)
    return None


def command_read(args: argparse.Namespace) -> int:
    runbook = state.absolute(args.runbook)
    path = inside(runbook, args.file)
    data = read_bytes(path)
    text = state.decoded(data, path)
    lines = text.splitlines(keepends=True)
    start, end = 0, len(lines)
    if args.section is not None:
        span = section_span(text.splitlines(), args.section)
        if span is None:
            fail(EXIT_USAGE, f"--section {args.section!r}: no such heading in {args.file}")
        start, end = span
    emit(
        {
            "path": str(path),
            "sha256": state.sha256_hex(data),
            "section": args.section,
            "lines": [start + 1, end],
        },
        "".join(lines[start:end]),
    )
    return EXIT_OK


def content_from(args: argparse.Namespace) -> bytes:
    if args.source is not None:
        return read_bytes(Path(args.source))
    return sys.stdin.buffer.read()


def command_put(args: argparse.Namespace) -> int:
    runbook = state.absolute(args.runbook)
    target = writable(runbook, args.file)
    rel = target.relative_to(runbook.resolve())
    kind = "design" if args.design else "output" if args.output else None
    artifact = rel.parts[0] == "artifacts"
    if artifact and kind is None:
        fail(EXIT_USAGE, f"--file {args.file}: a file under artifacts/ takes --design or --output")
    if kind and not artifact:
        fail(EXIT_USAGE, f"--design and --output apply to files under artifacts/, not {args.file}")
    data = content_from(args)
    created = not target.exists()
    if artifact:
        with state.update(runbook) as current:
            state.replace(target, data)
            records = [r for r in current["artifacts"] if r["path"] != rel.as_posix()]
            records.append({"path": rel.as_posix(), "kind": kind, "writer": "runbook put"})
            current["artifacts"] = records
    else:
        with state.lock(runbook):
            state.replace(target, data)
    emit(
        {
            "path": str(target),
            "sha256": state.sha256_hex(data),
            "bytes": len(data),
            "created": created,
        }
    )
    return EXIT_OK


def parse_blocks(text: str) -> list[tuple[str, str]]:
    """Split edit-block text into (old, new) pairs; exit 2 on any other shape."""
    blocks: list[tuple[str, str]] = []
    mode = "outside"
    old: list[str] = []
    new: list[str] = []
    for line in text.splitlines():
        if mode == "outside":
            if line == OLD_MARK:
                mode, old, new = "old", [], []
            elif line.strip():
                fail(
                    EXIT_USAGE,
                    f"edit blocks: text outside a block {line!r}; open one with {OLD_MARK}",
                )
        elif mode == "old":
            if line == SPLIT_MARK:
                mode = "new"
            else:
                old.append(line)
        elif line == NEW_MARK:
            blocks.append(("\n".join(old), "\n".join(new)))
            mode = "outside"
        else:
            new.append(line)
    if mode != "outside":
        fail(EXIT_USAGE, f"edit blocks: a block is not closed with {NEW_MARK}")
    if not blocks:
        fail(EXIT_USAGE, f"edit blocks: none found; write {OLD_MARK}, {SPLIT_MARK}, {NEW_MARK}")
    if any(not old for old, _ in blocks):
        fail(EXIT_USAGE, "edit blocks: an old text is empty; name the text to replace")
    return blocks


def nearest_line(text: str, wanted: str) -> int | None:
    import difflib

    lines = text.splitlines()
    first = wanted.splitlines()[0]
    if not lines:
        return None
    ratios = [difflib.SequenceMatcher(None, first, line).ratio() for line in lines]
    return ratios.index(max(ratios)) + 1


def apply_blocks(text: str, blocks: list[tuple[str, str]]) -> str:
    for number, (old, new) in enumerate(blocks, start=1):
        matched = text.count(old)
        if matched != 1:
            line = text.count("\n", 0, text.index(old)) + 1 if matched else nearest_line(text, old)
            raise state.Refusal({"block": number, "matched": matched, "nearest_line": line})
        text = text.replace(old, new, 1)
    return text


@state.verdict
def command_edit(args: argparse.Namespace) -> int:
    runbook = state.absolute(args.runbook)
    target = writable(runbook, args.file)
    blocks = parse_blocks(state.decoded(content_from(args), args.source or "edit blocks"))
    with state.lock(runbook):
        text = state.decoded(read_bytes(target), target)
        data = apply_blocks(text, blocks).encode("utf-8")
        state.replace(target, data)
    emit({"path": str(target), "sha256": state.sha256_hex(data), "blocks": len(blocks)})
    return EXIT_OK


def template(source: str, heading: str) -> str:
    """Return the first markdown fenced block after `## heading` in an asset."""
    path = asset(source)
    lines = read_bytes(path).decode("utf-8").splitlines(keepends=True)
    try:
        start = next(i for i, line in enumerate(lines) if line.rstrip() == f"## {heading}")
        opening = next(
            i for i in range(start + 1, len(lines)) if re.fullmatch(r"`{3,}markdown\s*", lines[i])
        )
    except StopIteration:
        fail(
            EXIT_PATH, f"{path}: no `## {heading}` heading with a markdown block; restore the file"
        )
    fence = lines[opening].strip()[: -len("markdown")]
    end = next((i for i in range(opening + 1, len(lines)) if lines[i].strip() == fence), None)
    if end is None:
        fail(
            EXIT_PATH,
            f"{path}: the block under `## {heading}` has no closing {fence}; restore the file",
        )
    return "".join(lines[opening + 1 : end])


def fill(text: str, values: dict[str, str]) -> tuple[str, list[str]]:
    filled = [key for key in values if key in text]
    for key in filled:
        text = text.replace(key, values[key])
    return text, filled


def common_values(runbook: Path) -> dict[str, str]:
    return {
        "[the run book's absolute path]": str(runbook),
        "[the absolute path of `plan.md` in the run book]": str(runbook / state.PLAN_FILE),
        "[the CLI prefix in full, with the script's absolute path]": CLI_PREFIX,
    }


def refuse_plan(message: str) -> NoReturn:
    raise state.Refusal({"refused": True, "unmet": [message], "legal": list(PLAN_PASSES)})


def plan_gate(current: dict, runbook: Path, form: str | None) -> tuple[str, str]:
    """Return (worked_by, form) for the plan to write, or raise a Refusal."""
    planning = current["planning"]
    if planning["stage"] != "planning" or planning["pass"] not in PLAN_PASSES:
        where = planning.get("pass") or planning["stage"]
        refuse_plan(f"the pass is {where}; move it to one of {', '.join(PLAN_PASSES)}")
    _, unmet = passes.gate(current, runbook, planning["pass"], "write") or ([], [])
    if unmet:
        raise state.Refusal({"refused": True, "unmet": unmet, "legal": list(PLAN_PASSES)})
    who = state.worked_by(current)
    if who == "undecided":
        refuse_plan("unit records: none; add each with `runbook line add --kind unit`")
    derived = state.plan_form(who, bool(current["subplans"]))
    if form not in (None, derived):
        raise state.Refusal({"refused": True, "form": form, "derived": derived, "worked_by": who})
    return who, derived


def plan_text(runbook: Path, parent: str | None, who: str, form: str) -> tuple[str, list[str]]:
    """The form's template with its paths and Run line filled, and the brackets it filled."""
    text = template(f"plan-{form}", f"{form.capitalize()} plan template")
    values = common_values(runbook)
    filled: list[str] = []
    if parent:
        values["[the parent plan's absolute path]"] = str(Path(parent) / state.PLAN_FILE)
    if form == "brief" or parent:
        arm = template("plan-brief", state.RUN_ARMS[(bool(parent), who)]).rstrip("\n")
        if form == "brief":
            text = text.replace(RUN_BRACKET, arm)
            filled.append(RUN_BRACKET)
        else:
            text = re.sub(r"^Run:.*$", lambda _: arm, text, count=1, flags=re.MULTILINE)
    text, more = fill(text, values)
    return text, filled + more


@state.verdict
def command_plan_new(args: argparse.Namespace) -> int:
    runbook = state.absolute(args.runbook)
    plan = runbook / state.PLAN_FILE
    filled: list[str] = []
    with state.update(runbook) as current:
        who, form = plan_gate(current, runbook, args.form)
        created = not plan.exists()
        if created:
            text, filled = plan_text(runbook, current["parent"], who, form)
            state.replace(plan, text.encode("utf-8"))
        if current["planning"]["pass"] != "write":
            state.enter_pass(current, "write")
    emit(
        {
            "plan": str(plan),
            "form": form,
            "worked_by": who,
            "filled": filled,
            "created": created,
        }
    )
    return EXIT_OK


def command_file_new(args: argparse.Namespace) -> int:
    runbook = state.absolute(args.runbook)
    name = args.name
    if not WORKER_NAME.fullmatch(name):
        fail(
            EXIT_USAGE,
            f"--name {name}: write unit-NAME.md, lane-NAME.md, or agent-NAME.md, with no slash",
        )
    target = runbook / name
    kind = state.worker_kind(name)
    filled: list[str] = []
    with state.update(runbook) as current:
        known = {line["id"] for line in state.of(current, "unit")}
        for unit in args.unit:
            if unit not in known:
                fail(EXIT_USAGE, f"--unit {unit}: no unit record has this name; add it first")
        created = not target.exists()
        if created:
            header = template("run-book-file", "Header")
            body = template(*BODY_HEADINGS[kind])
            values = {
                "[reader]": args.reader,
                "[the one agent or lane, by its Roster name]": args.reader,
                "[this file's name]": name,
                **common_values(runbook),
            }
            text, filled = fill(f"{header}\n{body}", values)
            state.replace(target, text.encode("utf-8"))
        current["files"] = [
            entry
            for entry in current["files"]
            if entry["name"] != name and (runbook / entry["name"]).exists()
        ]
        current["files"].append(
            {"name": name, "kind": kind, "reader": args.reader, "units": list(args.unit)}
        )
    emit(
        {
            "path": str(target),
            "kind": kind,
            "reader": args.reader,
            "units": list(args.unit),
            "filled": filled,
            "created": created,
        }
    )
    return EXIT_OK


def register(commands: argparse._SubParsersAction) -> None:
    show = command(commands, "show", "print a plugin reference or asset, or list their names")
    show.add_argument(
        "name", nargs="?", help="the file's name under references/ or assets/, without .md"
    )
    show.add_argument("--list", action="store_true", help="print every name instead of one file")
    show.set_defaults(run=command_show)

    read = command(commands, "read", "print a run-book file or one section of it")
    state.runbook_flag(read)
    read.add_argument("--file", required=True, help="the file's path relative to the run book")
    read.add_argument(
        "--section", help="a heading's text; prints it to the next heading of its level"
    )
    read.set_defaults(run=command_read)

    put = command(commands, "put", "write a whole run-book file from stdin or --from")
    state.runbook_flag(put)
    put.add_argument("--file", required=True, help="the file's path relative to the run book")
    put.add_argument("--from", dest="source", help="read the content from this file, not stdin")
    kind = put.add_mutually_exclusive_group()
    kind.add_argument(
        "--design", action="store_true", help="record an artifacts/ file as a design note"
    )
    kind.add_argument(
        "--output", action="store_true", help="record an artifacts/ file as work output"
    )
    put.set_defaults(run=command_put)

    edit = command(commands, "edit", "apply exact-match edit blocks from stdin or --from to a file")
    state.runbook_flag(edit)
    edit.add_argument("--file", required=True, help="the file's path relative to the run book")
    edit.add_argument(
        "--from", dest="source", help="read the edit blocks from this file, not stdin"
    )
    edit.set_defaults(run=command_edit)

    plan = command(commands, "plan", "create plan.md")
    plan_commands = plan.add_subparsers(dest="plan_command", required=True, metavar="SUBCOMMAND")
    plan_new = command(
        plan_commands,
        "new",
        "enter the write pass, creating plan.md from the form's template where it is missing",
    )
    state.runbook_flag(plan_new)
    plan_new.add_argument(
        "--form",
        choices=("lean", "brief"),
        help="the form the unit records derive; refused if it differs",
    )
    plan_new.set_defaults(run=command_plan_new)

    file = command(commands, "file", "create a worker file")
    file_commands = file.add_subparsers(dest="file_command", required=True, metavar="SUBCOMMAND")
    file_new = command(
        file_commands,
        "new",
        "record a worker file's reader and units, creating it from its template where it is missing",
    )
    state.runbook_flag(file_new)
    file_new.add_argument(
        "--name", required=True, help="unit-NAME.md, lane-NAME.md, or agent-NAME.md"
    )
    file_new.add_argument("--reader", required=True, help="the reader's Roster name")
    file_new.add_argument(
        "--unit", action="append", default=[], help="a unit record the file covers; repeatable"
    )
    file_new.set_defaults(run=command_file_new)
