"""The call form: one command line, one JSON object in, one JSON object out.

A command is named by its words, such as `record add`. It takes `--runbook DIR`,
`--from FILE`, and `--help`. A command that carries data reads one JSON object
from standard input or from `--from`; a command whose input has a body reads
the object alone on line 1, a blank line, then the body's bytes. The response
is one JSON object on line 1 of standard output, and the exit code says whose
move it is: 0 done, 1 the run book's state says no, 2 a malformed call, 3 a
path or the state file that cannot be read or written.
"""

import json
import os
import re
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from runbook_cli import layout

EXIT_OK, EXIT_NO, EXIT_MALFORMED, EXIT_PATH = 0, 1, 2, 3

DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class Reason(StrEnum):
    """Every reason a refusal of this script's commands carries."""

    ALREADY_LANDED = "already_landed"
    ANSWER_MISSING = "answer_missing"
    ARGUMENT_MISSING = "argument_missing"
    ATTEMPTS_SPENT = "attempts_spent"
    BASE_NOT_ANCESTOR = "base_not_ancestor"
    BODY_MISSING = "body_missing"
    COMMAND_UNKNOWN = "command_unknown"
    COMMIT_UNKNOWN = "commit_unknown"
    CONTEXT_MISSING = "context_missing"
    DOCUMENT_MISSING = "document_missing"
    FIELD_INVALID = "field_invalid"
    FIELD_MISSING = "field_missing"
    FIELD_UNKNOWN = "field_unknown"
    GATE_UNMET = "gate_unmet"
    HANDOFF_MISSING = "handoff_missing"
    ID_TAKEN = "id_taken"
    INPUT_MISSING = "input_missing"
    INPUT_NOT_JSON = "input_not_json"
    INPUT_NOT_OBJECT = "input_not_object"
    LOCK_BUSY = "lock_busy"
    MOVE_NOT_LEGAL = "move_not_legal"
    NO_REPOSITORY = "no_repository"
    NO_TRUNK = "no_trunk"
    NO_UNIT = "no_unit"
    NOT_AT_EXIT = "not_at_exit"
    NOT_CLOSED = "not_closed"
    NOT_ON_TRUNK = "not_on_trunk"
    NOT_PLANNING = "not_planning"
    NOT_PUBLISHED = "not_published"
    OPEN_RECORDS = "open_records"
    PARENT_CYCLE = "parent_cycle"
    PATH_UNREADABLE = "path_unreadable"
    PATH_UNWRITABLE = "path_unwritable"
    PATHS_OVERLAP = "paths_overlap"
    PLAN_CHANGED = "plan_changed"
    PLAN_MODE_FILE_CHANGED = "plan_mode_file_changed"
    RECORD_MISSING = "record_missing"
    RUN_LIVE = "run_live"
    RUN_NOT_FINISHING = "run_not_finishing"
    RUN_NOT_LIVE = "run_not_live"
    RUN_NOT_RUNNING = "run_not_running"
    RUN_NOT_STARTABLE = "run_not_startable"
    RUN_NOT_STOPPABLE = "run_not_stoppable"
    RUNBOOK_MISSING = "runbook_missing"
    SESSION_MISSING = "session_missing"
    SIZE_EXISTS = "size_exists"
    STAGE_CLOSED = "stage_closed"
    STATE_MISSING = "state_missing"
    STATUS_MOVE_MADE = "status_move_made"
    STORIES_UNCHECKED = "stories_unchecked"
    UNIT_HAS_FILES = "unit_has_files"
    UNIT_HAS_UNITS = "unit_has_units"
    UNITS_NOT_LANDED = "units_not_landed"
    VALIDATION_PROBLEMS = "validation_problems"
    WAVE_MISMATCH = "wave_mismatch"
    WAVES_PROBLEMS = "waves_problems"
    WORKER_ACTIVE = "worker_active"
    WORKER_HAS_FILES = "worker_has_files"
    WORKER_MISSING = "worker_missing"
    WORKER_NOT_REPORTING = "worker_not_reporting"


class Refusal(Exception):
    """A response of `{"ok": false, "reason": ...}` with its exit code and named fields."""

    def __init__(self, reason: Reason, code: int = EXIT_NO, **fields: object) -> None:
        super().__init__(reason)
        self.reason = reason
        self.code = code
        self.fields = fields

    def payload(self) -> dict:
        """The response object this refusal prints."""
        return {"ok": False, "reason": self.reason, **self.fields}


def malformed(reason: Reason, **fields: object) -> Refusal:
    """A refusal of a call that is malformed whatever the state, exit 2."""
    return Refusal(reason, EXIT_MALFORMED, **fields)


def unreadable(path: Path | str) -> Refusal:
    """A `path_unreadable` refusal naming `path`, exit 3."""
    return Refusal(Reason.PATH_UNREADABLE, EXIT_PATH, path=str(path))


def unwritable(path: Path | str) -> Refusal:
    """A `path_unwritable` refusal naming `path`, exit 3."""
    return Refusal(Reason.PATH_UNWRITABLE, EXIT_PATH, path=str(path))


def joined(path: str, key: str | int) -> str:
    return f"{path}.{key}" if path else str(key)


class Spec:
    """What one field's value may be; `check` returns the value or raises a refusal."""

    def check(self, value: object, path: str) -> object:
        raise NotImplementedError

    def names(self) -> list[str]:
        """The field names an object of this spec lists, for `--help`."""
        return []


@dataclass(frozen=True)
class Text(Spec):
    """A non-empty string, optionally matching a pattern or one of a set of choices."""

    pattern: re.Pattern[str] | None = None
    choices: tuple[str, ...] | None = None

    def check(self, value: object, path: str) -> object:
        if (
            not isinstance(value, str)
            or not value
            or (self.pattern is not None and not self.pattern.fullmatch(value))
            or (self.choices is not None and value not in self.choices)
        ):
            raise malformed(Reason.FIELD_INVALID, field=path)
        return value


TEXT = Text()
NAME = Text(pattern=layout.NAME)


@dataclass(frozen=True)
class Integer(Spec):
    """A JSON integer of at least `minimum`."""

    minimum: int = 1

    def check(self, value: object, path: str) -> object:
        if isinstance(value, bool) or not isinstance(value, int) or value < self.minimum:
            raise malformed(Reason.FIELD_INVALID, field=path)
        return value


@dataclass(frozen=True)
class Boolean(Spec):
    """A JSON boolean."""

    def check(self, value: object, path: str) -> object:
        if not isinstance(value, bool):
            raise malformed(Reason.FIELD_INVALID, field=path)
        return value


@dataclass(frozen=True)
class Items(Spec):
    """A JSON array whose every entry meets `item`, holding at least `minimum` entries."""

    item: Spec
    minimum: int = 0

    def check(self, value: object, path: str) -> object:
        if not isinstance(value, list) or len(value) < self.minimum:
            raise malformed(Reason.FIELD_INVALID, field=path)
        return [self.item.check(entry, joined(path, index)) for index, entry in enumerate(value)]


@dataclass(frozen=True)
class Nullable(Spec):
    """Either null or a value meeting `spec`."""

    spec: Spec

    def check(self, value: object, path: str) -> object:
        return None if value is None else self.spec.check(value, path)


@dataclass(frozen=True)
class Shape(Spec):
    """A JSON object: each required field present, no field outside `required` and `optional`."""

    required: Mapping[str, Spec] = field(default_factory=dict)
    optional: Mapping[str, Spec] = field(default_factory=dict)

    def check(self, value: object, path: str) -> object:
        if not isinstance(value, dict):
            raise malformed(Reason.FIELD_INVALID, field=path)
        for name in self.required:
            if name not in value:
                raise malformed(Reason.FIELD_MISSING, field=joined(path, name))
        for name in value:
            if name not in self.required and name not in self.optional:
                raise malformed(Reason.FIELD_UNKNOWN, field=joined(path, name))
        specs = {**self.required, **self.optional}
        return {name: specs[name].check(entry, joined(path, name)) for name, entry in value.items()}

    def names(self) -> list[str]:
        return [*self.required, *self.optional]


@dataclass(frozen=True)
class Choice(Spec):
    """A JSON object whose field `key` selects the shape the rest of it takes."""

    key: str
    shapes: Mapping[str, Shape]

    def check(self, value: object, path: str) -> object:
        if not isinstance(value, dict):
            raise malformed(Reason.FIELD_INVALID, field=path)
        if self.key not in value:
            raise malformed(Reason.FIELD_MISSING, field=joined(path, self.key))
        chosen = value[self.key]
        if not isinstance(chosen, str) or chosen not in self.shapes:
            raise malformed(Reason.FIELD_INVALID, field=joined(path, self.key))
        return self.shapes[chosen].check(value, path)

    def names(self) -> list[str]:
        return list(dict.fromkeys(name for shape in self.shapes.values() for name in shape.names()))


@dataclass(frozen=True)
class Open(Spec):
    """A JSON object with `required` checked and every other field left to the command."""

    required: Mapping[str, Spec]

    def check(self, value: object, path: str) -> object:
        if not isinstance(value, dict):
            raise malformed(Reason.FIELD_INVALID, field=path)
        for name, spec in self.required.items():
            if name not in value:
                raise malformed(Reason.FIELD_MISSING, field=joined(path, name))
            spec.check(value[name], joined(path, name))
        return value

    def names(self) -> list[str]:
        return list(self.required)


@dataclass(frozen=True)
class Call:
    """One parsed call: the run book's absolute path, the JSON object, and the body's bytes."""

    runbook: Path | None
    data: dict
    body: bytes = b""


Reply = dict | tuple[dict, bytes]


@dataclass(frozen=True)
class Command:
    """One command: its words, its handler, its input's spec, and whether it takes a run book.

    `fields` is None for a command that carries no data. `body` marks a command
    whose input holds content below the object. The handler returns the fields
    of its success response, or those fields and the text printed below them.
    """

    name: str
    run: Callable[[Call], Reply]
    fields: Spec | None = None
    body: bool = False
    runbook: bool = True


def object_of(text: bytes) -> dict:
    """The one JSON object `text` holds, or the refusal its defect names."""
    if not text.strip():
        raise malformed(Reason.INPUT_MISSING)
    try:
        decoded = text.decode("utf-8")
    except UnicodeDecodeError as error:
        raise malformed(Reason.INPUT_NOT_JSON) from error
    decoder = json.JSONDecoder()
    stripped = decoded.lstrip()
    try:
        value, end = decoder.raw_decode(stripped)
    except ValueError as error:
        raise malformed(Reason.INPUT_NOT_JSON) from error
    if not isinstance(value, dict) or stripped[end:].strip():
        raise malformed(Reason.INPUT_NOT_OBJECT)
    return value


def split_body(text: bytes) -> tuple[dict, bytes]:
    """The object on line 1 and the bytes after the blank line below it."""
    head, newline, rest = text.partition(b"\n")
    data = object_of(head)
    if not newline or not rest.startswith(b"\n") or not rest[1:]:
        return data, b""
    return data, rest[1:]


@dataclass
class Argv:
    words: list[str] = field(default_factory=list)
    runbook: str | None = None
    source: str | None = None
    help: bool = False
    unknown: bool = False


def parse_argv(argv: list[str]) -> Argv:
    parsed = Argv()
    tokens = iter(argv)
    for token in tokens:
        if token in ("--runbook", "--from"):
            value = next(tokens, None)
            if value is None:
                parsed.unknown = token == "--from"
                continue
            if token == "--runbook":
                parsed.runbook = value
            else:
                parsed.source = value
        elif token in ("--help", "-h"):
            parsed.help = True
        elif token.startswith("-"):
            parsed.unknown = True
        else:
            parsed.words.append(token)
    return parsed


def emit(payload: dict, text: bytes | None = None) -> None:
    stream = sys.stdout.buffer
    stream.write(json.dumps(payload, ensure_ascii=False).encode() + b"\n")
    if text is not None:
        stream.write(b"\n" + text)
    stream.flush()


def help_payload(command: Command) -> dict:
    flags = ["--runbook DIR"] if command.runbook else []
    if command.fields is not None:
        flags.append("[--from FILE]")
    usage = " ".join(["runbook", command.name, *flags])
    if command.body:
        usage += " <<'TEXT'"
    elif command.fields is not None:
        usage += " <<'JSON'"
    names = command.fields.names() if command.fields is not None else []
    return {"ok": True, "usage": usage, "fields": names}


def read_input(argv: Argv) -> bytes:
    if argv.source is None:
        return sys.stdin.buffer.read()
    path = Path(os.path.abspath(argv.source))
    try:
        return path.read_bytes()
    except OSError as error:
        raise unreadable(path) from error


def parse_call(command: Command, argv: Argv) -> Call:
    if command.runbook and argv.runbook is None:
        raise malformed(Reason.ARGUMENT_MISSING, argument="--runbook")
    data: dict = {}
    body = b""
    if command.fields is not None:
        raw = read_input(argv)
        if command.body:
            data, body = split_body(raw)
        else:
            data = object_of(raw)
        data = command.fields.check(data, "")
        if command.body and not body:
            raise malformed(Reason.BODY_MISSING)
    runbook = None
    if command.runbook and argv.runbook is not None:
        runbook = Path(os.path.abspath(os.path.expanduser(argv.runbook)))
        if not runbook.is_dir():
            raise Refusal(Reason.RUNBOOK_MISSING, EXIT_PATH, path=str(runbook))
    return Call(runbook=runbook, data=data, body=body)


def main(argv: list[str], commands: Mapping[str, Command]) -> int:
    """Run one call and print its response; return the exit code."""
    parsed = parse_argv(argv)
    command = commands.get(" ".join(parsed.words))
    try:
        if command is None or parsed.unknown:
            raise malformed(Reason.COMMAND_UNKNOWN)
        if parsed.help:
            emit(help_payload(command))
            return EXIT_OK
        reply = command.run(parse_call(command, parsed))
    except Refusal as refusal:
        emit(refusal.payload())
        return refusal.code
    fields, text = reply if isinstance(reply, tuple) else (reply, None)
    emit({"ok": True, **fields}, text)
    return EXIT_OK


def table(commands: Iterable[Command]) -> dict[str, Command]:
    """The commands keyed by their words."""
    return {command.name: command for command in commands}
