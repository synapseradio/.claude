"""Readiness records: line add, line set, line drop."""

import argparse
from datetime import date

from runbook_cli.state import (
    DATE,
    EXIT_OK,
    EXIT_USAGE,
    absolute,
    command,
    emit,
    fail,
    now,
    runbook_flag,
    update,
)

SIZE_QUESTIONS = ("isolation", "repos", "sessions", "subplans")
DECISION_SOURCES = ("said", "shown", "inferred")
NAMED = ("contract", "unit")

# Per kind: the flags it requires, then the optional flags with their defaults.
ADD_FIELDS: dict[str, tuple[tuple[str, ...], dict[str, object]]] = {
    "intent": (("text",), {}),
    "story": (("text", "done_when"), {}),
    "size": (("question", "answer", "fact"), {}),
    "tool": (("job", "text"), {}),
    "decision": (("text", "source"), {"status": "open"}),
    "known": (("text", "source", "read_on"), {}),
    "assumed": (("text", "evidence"), {}),
    "must-verify": (("text", "check"), {}),
    "must-determine": (("text",), {}),
    "contract": (("name", "status", "boundary"), {}),
    "unit": (("name", "changes", "owns"), {"provides": [], "consumes": [], "waits": []}),
    "side": (("text",), {}),
}
FIXED_FIELDS = {
    "intent": {"status": "open"},
    "tool": {"source": "found"},
    "must-verify": {"status": "open"},
    "must-determine": {"status": "open"},
    "side": {"status": "running"},
}
STATUSES = {
    "intent": ("open", "confirmed"),
    "decision": ("open", "confirmed"),
    "must-verify": ("checked",),
    "must-determine": ("answered",),
    "contract": ("open", "fixed"),
    "side": ("landed",),
}
EDITABLE = {
    "story": ("text", "done_when"),
    "size": ("answer", "fact"),
    "tool": ("job", "text"),
    "decision": ("text", "source"),
    "known": ("text", "source", "read_on"),
    "assumed": ("text", "evidence"),
    "must-verify": ("text", "check"),
    "must-determine": ("text",),
    "contract": ("boundary",),
    "unit": ("changes", "owns", "provides", "consumes", "waits"),
    "side": ("text",),
    "intent": ("text",),
}
# The flags each status reads itself, in place of changing the record's field of that name.
STATUS_FLAGS = {
    ("intent", "confirmed"): ("by",),
    ("must-verify", "checked"): ("known_text", "source"),
    ("must-determine", "answered"): ("text", "source"),
    ("side", "landed"): ("sha", "subject"),
}
STATUS_ONLY = ("by", "known_text", "sha", "subject")
FIELD_FLAGS = (
    "text", "done_when", "question", "answer", "fact", "job", "source", "status", "read_on",
    "evidence", "check", "name", "boundary", "changes", "owns", "provides", "consumes", "waits",
)  # fmt: skip


def flag(field: str) -> str:
    return "--" + field.replace("_", "-")


def given(args: argparse.Namespace, fields: tuple[str, ...]) -> dict[str, object]:
    return {
        field: getattr(args, field) for field in fields if getattr(args, field, None) is not None
    }


def parse_waits(values: list[str]) -> list[dict]:
    waits = []
    for value in values:
        unit, sep, needs = value.partition(":")
        if not sep or not unit.strip() or not needs.strip():
            fail(EXIT_USAGE, f"--waits: '{value}' is not 'UNIT: needs'; name the unit and the need")
        waits.append({"unit": unit.strip(), "needs": needs.strip()})
    return waits


def decision_source(value: object) -> object:
    if value not in DECISION_SOURCES:
        fail(EXIT_USAGE, f"--source: a decision's source is one of {', '.join(DECISION_SOURCES)}")
    return value


def checked_value(kind: str, field: str, value: object) -> object:
    """Validate one field's value for its kind, returning it in the form the record holds."""
    if field == "question" and value not in SIZE_QUESTIONS:
        fail(EXIT_USAGE, f"--question: '{value}' is not one of {', '.join(SIZE_QUESTIONS)}")
    if field == "source" and kind == "decision":
        decision_source(value)
    if field == "read_on" and not DATE.fullmatch(str(value)):
        fail(EXIT_USAGE, f"--read-on: '{value}' is not a date; write YYYY-MM-DD")
    if field == "status" and value not in STATUSES.get(kind, ()):
        fail(EXIT_USAGE, f"--status: a {kind} record takes none of '{value}'")
    if field == "waits":
        return parse_waits(value)
    return value


def next_id(readiness: list[dict], kind: str) -> str:
    numbers = [
        int(line["id"].rsplit("-", 1)[1])
        for line in readiness
        if line["kind"] == kind and line["id"].rsplit("-", 1)[-1].isdigit()
    ]
    return f"{kind}-{max(numbers, default=0) + 1}"


def find(state: dict, record_id: str) -> dict:
    record = next((line for line in state["readiness"] if line["id"] == record_id), None)
    if record is None:
        fail(
            EXIT_USAGE,
            f"ID: no record '{record_id}'; list the records with "
            "`runbook read --runbook DIR --file artifacts/readiness.md`",
        )
    return record


def command_add(args: argparse.Namespace) -> int:
    kind = args.kind
    required, optional = ADD_FIELDS[kind]
    foreign = [flag(f) for f in given(args, FIELD_FLAGS) if f not in required and f not in optional]
    if foreign:
        fail(EXIT_USAGE, f"{', '.join(foreign)}: a {kind} record takes no such field; drop it")
    missing = [flag(field) for field in required if getattr(args, field) is None]
    if missing:
        fail(EXIT_USAGE, f"{', '.join(missing)}: required for a {kind} record")
    values = given(args, (*required, *optional))
    fields = {f: checked_value(kind, f, v) for f, v in values.items()}
    with update(absolute(args.runbook)) as state:
        readiness = state["readiness"]
        if kind in NAMED:
            record_id = fields.pop("name")
            if any(line["id"] == record_id for line in readiness):
                fail(EXIT_USAGE, f"--name: a record named '{record_id}' exists; pick another name")
        else:
            record_id = next_id(readiness, kind)
        record = {"kind": kind, "id": record_id, **FIXED_FIELDS.get(kind, {})}
        record |= {field: default for field, default in optional.items()}
        record |= fields
        readiness.append(record)
    emit({"id": record_id, "kind": kind})
    return EXIT_OK


def set_status(state: dict, record: dict, args: argparse.Namespace) -> list[str]:
    """Move a record to --status, returning the ids of the records the move creates."""
    kind, status = record["kind"], args.status
    checked_value(kind, "status", status)
    readiness = state["readiness"]
    if kind == "intent" and status == "open":
        record.pop("by", None)
        record["status"] = status
        return []
    if kind == "intent":
        if not args.by:
            fail(EXIT_USAGE, "--by: confirming an intent needs who confirmed it and their words")
        record.update(status=status, by=args.by)
        return []
    if kind == "must-verify":
        if not args.known_text or not args.source:
            fail(EXIT_USAGE, "--known-text, --source: checking a must-verify needs both")
        known_id = next_id(readiness, "known")
        readiness.append({
            "kind": "known", "id": known_id, "text": args.known_text, "source": args.source,
            "read_on": date.today().isoformat(),
        })  # fmt: skip
        record.update(status=status, result=known_id)
        return [known_id]
    if kind == "must-determine":
        if not args.text:
            fail(EXIT_USAGE, "--text: answering a must-determine needs the answer as --text")
        source = decision_source(args.source or "said")
        decision_id = next_id(readiness, "decision")
        readiness.append({
            "kind": "decision", "id": decision_id, "text": args.text, "source": source,
            "status": "confirmed",
        })  # fmt: skip
        record.update(status=status, decision=decision_id)
        return [decision_id]
    if kind == "side":
        if not args.sha or not args.subject:
            fail(EXIT_USAGE, "--sha, --subject: a landed side record needs both")
        record.update(status=status, sha=args.sha, subject=args.subject)
        return []
    record["status"] = status
    return []


def command_set(args: argparse.Namespace) -> int:
    with update(absolute(args.runbook)) as state:
        record = find(state, args.id)
        kind = record["kind"]
        consumed = STATUS_FLAGS.get((kind, args.status), ())
        stray = [flag(field) for field in given(args, STATUS_ONLY) if field not in consumed]
        if stray:
            change = f"--status {args.status}" if args.status else "a change without --status"
            fail(EXIT_USAGE, f"{', '.join(stray)}: {change} on a {kind} record reads no such flag")
        edits = {
            field: value
            for field, value in given(args, FIELD_FLAGS).items()
            if field != "status" and field not in consumed
        }
        if kind == "assumed" and "check" in edits:
            converted = {
                "kind": "must-verify", "id": next_id(state["readiness"], "must-verify"),
                "text": edits.get("text", record["text"]), "check": edits["check"],
                "status": "open",
            }  # fmt: skip
            state["readiness"][state["readiness"].index(record)] = converted
            emit({"id": converted["id"], "status": "open", "created": [], "was": args.id})
            return EXIT_OK
        foreign = [flag(field) for field in edits if field not in EDITABLE.get(kind, ())]
        if foreign:
            fail(EXIT_USAGE, f"{', '.join(foreign)}: a {kind} record has no such field to change")
        for field, value in edits.items():
            record[field] = checked_value(kind, field, value)
        created = set_status(state, record, args) if args.status else []
    emit({"id": args.id, "status": record.get("status"), "created": created})
    return EXIT_OK


def command_drop(args: argparse.Namespace) -> int:
    with update(absolute(args.runbook)) as state:
        state["readiness"].remove(find(state, args.id))
        state["events"].append(
            {"at": now(), "by": "runbook", "kind": "note", "text": f"dropped {args.id}"}
        )
    emit({"dropped": args.id})
    return EXIT_OK


def field_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--text", help="the record's text; for an answered must-determine, the answer"
    )
    parser.add_argument("--done-when", dest="done_when", help="a story's check")
    parser.add_argument("--question", help=f"a size question: {', '.join(SIZE_QUESTIONS)}")
    parser.add_argument("--answer", help="a size question's answer")
    parser.add_argument("--fact", help="the fact that decided a size answer")
    parser.add_argument("--job", help="the job a tool does")
    parser.add_argument(
        "--source", help=f"a known record's source, or a decision's: {', '.join(DECISION_SOURCES)}"
    )
    parser.add_argument("--read-on", dest="read_on", help="the date a known record was read")
    parser.add_argument("--evidence", help="what an assumed record rests on")
    parser.add_argument("--check", help="the check a must-verify record runs")
    parser.add_argument("--boundary", help="the boundary a contract fixes")
    parser.add_argument("--changes", help="what a unit changes")
    parser.add_argument("--owns", nargs="+", help="each path or path#region a unit owns")
    parser.add_argument(
        "--provides", nargs="*", help="each contract a unit provides; no value clears them"
    )
    parser.add_argument(
        "--consumes", nargs="*", help="each contract a unit consumes; no value clears them"
    )
    parser.add_argument(
        "--waits", nargs="*", help="each 'UNIT: needs' a unit waits on; no value clears them"
    )


def register(commands: argparse._SubParsersAction) -> None:
    line = command(commands, "line", "add, change, or drop a readiness record")
    nested = line.add_subparsers(dest="line_command", required=True, metavar="SUBCOMMAND")

    add = command(nested, "add", "add a readiness record")
    runbook_flag(add)
    add.add_argument("--kind", required=True, choices=tuple(ADD_FIELDS), help="the record's kind")
    add.add_argument("--name", help="a contract's or a unit's name, which is its id")
    add.add_argument("--status", help="a decision's or a contract's status")
    field_arguments(add)
    add.set_defaults(run=command_add)

    change = command(
        nested,
        "set",
        "change a record; answer a must-determine with --status answered --text ANSWER "
        "[--source said|shown|inferred, default said], which adds its confirmed decision record",
    )
    runbook_flag(change)
    change.add_argument("id", metavar="ID", help="the record's id, or a contract's or unit's name")
    change.add_argument("--status", help="the record's new status")
    change.add_argument("--by", help="who confirmed an intent, and their words")
    change.add_argument("--known-text", dest="known_text", help="the known record a check found")
    change.add_argument("--sha", help="a landed side record's commit")
    change.add_argument("--subject", help="a landed side record's commit subject")
    field_arguments(change)
    change.set_defaults(run=command_set, name=None)

    drop = command(nested, "drop", "remove a record")
    runbook_flag(drop)
    drop.add_argument("id", metavar="ID", help="the record's id, or a contract's or unit's name")
    drop.set_defaults(run=command_drop)
