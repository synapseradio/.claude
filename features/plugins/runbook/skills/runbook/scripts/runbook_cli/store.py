"""The stored JSON of a run book: load it, change it under the lock, save it, and render from it.

`state.json` holds every part of a run book. A command reads it with `load`, or
changes it inside `change`, which takes `.state.lock`, loads, and on a clean
exit saves: every rendered Markdown file is written from the new state, each
rendered file no longer rendered is removed, every directory left empty is
removed, and `state.json` is written last. A refusal raised inside `change`
leaves every file as it was, so a command tests every condition before it
writes a free file.

The state object's keys:

- `schema`, `name` (the plan's name), `directory` (the `directory` of `open`)
- `repositories`: each `{"root", "primary", "trunk", "base_sha"}` recorded, the first one first
- `planning`: `{"stage", "pass", "wait", "published"}`; `published` is null or
  `{"plan_mode_file", "sha256", "held_sha256"}`, which `status` reads in stage published
- `records`: every record, in the order added; `numbers`: the last number given per kind
- `plan`: the plan's stored fields; `workers`: every stored worker, in the order set
- `work`: per unit name, `{"notes", "context", "logs", "landing"}`
- `documents`, `answers` (researchers' names), `logs` (top-level log names), `handoffs`
- `waves`: the order `waves` stored, or null; `run`: the run object; `events`: the run's events
- `rendered`: the relative path of each file the last save rendered
"""

import contextlib
import fcntl
import hashlib
import json
import os
import shutil
import tempfile
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from runbook_cli import layout
from runbook_cli.call import EXIT_NO, EXIT_PATH, Reason, Refusal, unwritable

SCHEMA = 2
LOCK_SECONDS = 10
FAR = 1 << 30
LIVE = ("running", "finishing")


def now() -> str:
    """The current time in UTC, to the second, as ISO 8601."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def today() -> str:
    """Today's date in UTC as `YYYY-MM-DD`."""
    return now()[:10]


def sha256_hex(data: bytes) -> str:
    """The hex sha256 of `data`."""
    return hashlib.sha256(data).hexdigest()


def fresh_planning(pass_name: str) -> dict:
    """The planning section at `pass_name`, waiting on nothing and not published."""
    return {"stage": "planning", "pass": pass_name, "wait": {"on": "nothing"}, "published": None}


def new_state(name: str, directory: str, repository: dict | None) -> dict:
    """A fresh state: stage planning at the align pass, waiting on nothing, run not_approved."""
    return {
        "schema": SCHEMA,
        "name": name,
        "directory": directory,
        "repositories": [repository] if repository else [],
        "planning": fresh_planning("align"),
        "records": [],
        "numbers": {},
        "plan": {},
        "workers": [],
        "work": {},
        "documents": [],
        "answers": [],
        "logs": [],
        "handoffs": [],
        "waves": None,
        "run": {"state": "not_approved"},
        "events": [],
        "rendered": [],
    }


def load(runbook: Path) -> dict:
    """The state stored in `runbook`, read without the lock.

    Refuses `state_missing` (exit 3, `path`) where `state.json` is absent,
    unreadable, not a JSON object, or of another schema.
    """
    path = runbook / layout.STATE
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refusal(Reason.STATE_MISSING, EXIT_PATH, path=str(path)) from error
    if not isinstance(state, dict) or state.get("schema") != SCHEMA:
        raise Refusal(Reason.STATE_MISSING, EXIT_PATH, path=str(path))
    return state


@contextlib.contextmanager
def locked(runbook: Path) -> Iterator[None]:
    """Hold `.state.lock` for the block; refuse `lock_busy` (exit 3) after ten seconds."""
    lock_path = runbook / layout.LOCK
    try:
        handle = lock_path.open("a")
    except OSError as error:
        raise unwritable(lock_path) from error
    with handle:
        deadline = time.monotonic() + LOCK_SECONDS
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError as error:
                if time.monotonic() > deadline:
                    raise Refusal(Reason.LOCK_BUSY, EXIT_PATH) from error
                time.sleep(0.05)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


@contextlib.contextmanager
def change(runbook: Path) -> Iterator[dict]:
    """Load the state under the lock, yield it to be changed, and save it when the block ends.

    A refusal or any other exception raised in the block propagates and nothing is saved.
    """
    with locked(runbook):
        state = load(runbook)
        yield state
        save(runbook, state)


def save(runbook: Path, state: dict) -> None:
    """Render every Markdown file from `state`, remove the stale ones, then write `state.json`.

    Writes each file by rename. Removes each file the previous save rendered that
    this one does not, then every empty directory under `units/`, `questions/`, and
    `handoffs/`. Refuses `path_unwritable` (exit 3, `path`) on a write that fails.
    """
    from runbook_cli import render

    files = render.files(runbook, state)
    for relative, text in files.items():
        write(runbook, relative, text.encode())
    for relative in state.get("rendered", []):
        if relative not in files:
            (runbook / relative).unlink(missing_ok=True)
    state["rendered"] = sorted(files)
    prune(runbook)
    write(runbook, layout.STATE, (json.dumps(state, indent=2, ensure_ascii=False) + "\n").encode())


def write(runbook: Path, relative: str, content: bytes) -> Path:
    """Write `content` to the file at `relative` in `runbook` by rename, making its directories.

    Leaves a file whose bytes already match untouched. Returns the absolute path.
    """
    path = runbook / relative
    try:
        if path.is_file() and path.read_bytes() == content:
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".tmp-", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        os.replace(temporary, path)
    except OSError as error:
        raise unwritable(path) from error
    return path


def remove(runbook: Path, relative: str) -> None:
    """Remove the file or directory at `relative` in `runbook`, whichever is there."""
    path = runbook / relative
    try:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    except OSError as error:
        raise unwritable(path) from error


def prune(runbook: Path) -> None:
    """Remove every empty directory under `units/`, `questions/`, and `handoffs/`, deepest first."""
    for top in (layout.UNITS, layout.QUESTIONS, layout.HANDOFFS):
        root = runbook / top
        if not root.is_dir():
            continue
        for directory, _, _ in sorted(os.walk(root), key=lambda entry: -len(entry[0])):
            with contextlib.suppress(OSError):
                Path(directory).rmdir()


def records(state: dict, kind: str | None = None) -> list[dict]:
    """Every record of `kind`, or every record, in the order added."""
    return [entry for entry in state["records"] if kind is None or entry["kind"] == kind]


def open_ids(state: dict, *kinds: str) -> list[str]:
    """The ids of the records of `kinds` whose status is open, in the order added."""
    return [e["id"] for e in state["records"] if e["kind"] in kinds and e.get("status") == "open"]


def record(state: dict, record_id: str) -> dict | None:
    """The record whose id is `record_id`, or None."""
    return next((entry for entry in state["records"] if entry["id"] == record_id), None)


def unit(state: dict, name: str) -> dict | None:
    """The unit record named `name` at any depth, or None."""
    found = record(state, name)
    return found if found is not None and found["kind"] == "unit" else None


def require_record(state: dict, record_id: str, kind: str | None = None) -> dict:
    """The record `record_id` (of `kind` where given); refuses `record_missing` (exit 1, `id`)."""
    found = record(state, record_id)
    if found is None or (kind is not None and found["kind"] != kind):
        raise Refusal(Reason.RECORD_MISSING, EXIT_NO, id=record_id)
    return found


def require_unit(state: dict, name: str) -> dict:
    """The unit record named `name`; refuses `record_missing` (exit 1, `id`) where none is."""
    return require_record(state, name, "unit")


def children(state: dict, name: str | None) -> list[str]:
    """The names of the units whose `parent` is `name` (None: the top-level units), in the order added."""
    return [entry["id"] for entry in records(state, "unit") if entry.get("parent") == name]


def ancestors(state: dict, name: str) -> list[str]:
    """The names of the units `name` is under, outermost first."""
    chain: list[str] = []
    current = unit(state, name)
    while current is not None and current.get("parent") and current["parent"] not in chain:
        chain.insert(0, current["parent"])
        current = unit(state, current["parent"])
    return chain


def chain(state: dict, name: str) -> list[str]:
    """The ancestors of `name`, outermost first, then `name`: the steps of its directory."""
    return [*ancestors(state, name), name]


def under(state: dict, name: str) -> list[str]:
    """The names of every unit under `name` at any depth, each parent ahead of its units."""
    found: list[str] = []
    for child in children(state, name):
        found += [child, *under(state, child)]
    return found


def is_leaf(state: dict, name: str) -> bool:
    """Whether the unit `name` holds no unit."""
    return not children(state, name)


def leaves(state: dict) -> list[str]:
    """The names of every leaf unit at any depth, in the order added."""
    return [entry["id"] for entry in records(state, "unit") if is_leaf(state, entry["id"])]


def leaves_under(state: dict, name: str) -> list[str]:
    """The leaves `name` covers: itself where it is a leaf, else every leaf under it."""
    if is_leaf(state, name):
        return [name]
    return [each for each in under(state, name) if is_leaf(state, each)]


def workers(state: dict, role: str | None = None) -> list[dict]:
    """Every stored worker of `role`, or every stored worker, in the order first set."""
    return [entry for entry in state["workers"] if role is None or entry["role"] == role]


def worker(state: dict, name: str) -> dict | None:
    """The stored worker named `name`, or None."""
    return next((entry for entry in state["workers"] if entry["name"] == name), None)


def holds(state: dict, entry: dict, name: str) -> bool:
    """Whether the worker `entry` holds the unit `name`: its `units` names it or an ancestor."""
    named = set(entry.get("units", []))
    return bool(named & set(chain(state, name)))


def holder(state: dict, name: str) -> dict | None:
    """The first stored worker that holds the unit `name`, or None."""
    return next((entry for entry in state["workers"] if holds(state, entry, name)), None)


def held_leaves(state: dict, entry: dict) -> list[str]:
    """The leaves the worker `entry` holds, in the stored order of waves, else in the order added."""
    held = [name for name in leaves(state) if holds(state, entry, name)]
    order = wave_order(state)
    if order:
        return sorted(held, key=lambda name: order.index(name) if name in order else FAR)
    return held


def stored_waves(state: dict) -> list[list[str]]:
    """The waves `waves` stored, wave by wave; empty before one is stored."""
    return (state.get("waves") or {}).get("waves", [])


def wave_order(state: dict) -> list[str]:
    """The leaves of the stored waves, wave by wave, or an empty list before `waves` stores one."""
    return [name for members in stored_waves(state) for name in members]


def wave_of(state: dict, name: str) -> int | None:
    """The stored wave number of the leaf `name`, or None."""
    for number, members in enumerate(stored_waves(state), start=1):
        if name in members:
            return number
    return None


def wave_span(state: dict, name: str) -> tuple[int, int] | None:
    """The first and last stored wave of the leaves `name` covers, or None where none has one."""
    numbers = [wave_of(state, leaf) for leaf in leaves_under(state, name)]
    known = [number for number in numbers if number is not None]
    return (min(known), max(known)) if known else None


def entry_order(state: dict, names: list[str]) -> list[str]:
    """`names` ordered by the earliest wave of the leaves under each, then by name."""

    def key(name: str) -> tuple[int, str]:
        span = wave_span(state, name)
        return (span[0] if span else FAR, name)

    return sorted(names, key=key)


def size_answer(state: dict, question: str) -> str | None:
    """The answer of the size record for `question` (`repos`, `sessions`, `isolation`), or None."""
    found = next((entry for entry in records(state, "size") if entry["question"] == question), None)
    return found["answer"] if found else None


def worked_by(state: dict) -> str:
    """`undecided` with no unit record, `session` with one, `coordinator` with more."""
    count = len(records(state, "unit"))
    if count == 0:
        return "undecided"
    return "session" if count == 1 else "coordinator"


def form(state: dict) -> str:
    """`lean` where the session works the plan itself, `brief` otherwise."""
    return "lean" if worked_by(state) == "session" else "brief"


def stage(state: dict) -> str:
    """The stage: `planning`, `published`, or `approved`."""
    return state["planning"]["stage"]


def require_open(state: dict) -> None:
    """Refuse `stage_closed` (exit 1, `stage`) where the stage is approved."""
    if stage(state) == "approved":
        raise Refusal(Reason.STAGE_CLOSED, EXIT_NO, stage="approved")


def require_planning(state: dict) -> None:
    """Refuse `not_planning` (exit 1, `stage`) where the stage is other than planning."""
    if stage(state) != "planning":
        raise Refusal(Reason.NOT_PLANNING, EXIT_NO, stage=stage(state))


def work(state: dict, name: str) -> dict:
    """What is kept for the unit `name` beyond its record: `notes`, `context`, `logs`, `landing`."""
    return state["work"].setdefault(name, {"notes": [], "context": [], "logs": [], "landing": None})


def landing(state: dict, name: str) -> dict | None:
    """The landing stored on the unit `name`, or None."""
    return work(state, name)["landing"]


def set_landing(state: dict, name: str, value: dict) -> None:
    """Store `value` as the landing of the unit `name`."""
    work(state, name)["landing"] = value


def append_event(state: dict, kind: str, **fields: object) -> dict:
    """Append one run event `{"at", "kind", ...fields}` to the log and return it."""
    event = {"at": now(), "kind": kind, **fields}
    state["events"].append(event)
    return event


def repositories(state: dict) -> list[dict]:
    """Each recorded repository, the first recorded first."""
    return state["repositories"]


def unit_dir(state: dict, name: str) -> str:
    """The directory of the unit `name`, relative to the run book."""
    return layout.unit_dir(chain(state, name))


def unit_file(state: dict, name: str) -> str:
    """The path of the unit's `unit.md`, relative to the run book."""
    return layout.unit_file(chain(state, name))


def held_files(state: dict) -> list[str]:
    """The `unit.md` of every unit that holds units, in the walk `held_sha256` takes.

    The walk starts at each top-level unit in entry order; a unit that holds units
    gives its own `unit.md`, then its held units are walked in entry order.
    """

    def walk(name: str) -> list[str]:
        held = children(state, name)
        if not held:
            return []
        found = [unit_file(state, name)]
        for child in entry_order(state, held):
            found += walk(child)
        return found

    return [path for top in entry_order(state, children(state, None)) for path in walk(top)]


def plan_sha256(runbook: Path) -> str | None:
    """The sha256 of the run book's `plan.md`, or None where it cannot be read."""
    return file_sha256(runbook / layout.PLAN)


def held_sha256(runbook: Path, state: dict) -> str | None:
    """The sha256 of the bytes of `held_files`, concatenated; None where no unit holds units."""
    paths = held_files(state)
    if not paths:
        return None
    data = b""
    for relative in paths:
        try:
            data += (runbook / relative).read_bytes()
        except OSError:
            return None
    return sha256_hex(data)


def file_sha256(path: Path) -> str | None:
    """The sha256 of the file at `path`, or None where it cannot be read."""
    try:
        return sha256_hex(path.read_bytes())
    except OSError:
        return None


def next_id(state: dict, kind: str) -> str:
    """The id of the next record of `kind`: the kind, a hyphen, and the next unused number."""
    number = state["numbers"].get(kind, 0)
    taken = {entry["id"] for entry in state["records"]}
    while True:
        number += 1
        if f"{kind}-{number}" not in taken:
            state["numbers"][kind] = number
            return f"{kind}-{number}"
