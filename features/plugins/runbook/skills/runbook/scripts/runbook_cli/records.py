"""The record commands: `record add`, `record set`, `record drop`, and `record list`.

A record's `kind` selects its fields (`command-line.md` sections 3.11 to 3.13).
A unit's or a contract's id is its name; every other id is the kind, a hyphen,
and the next number of that kind. A unit record with `parent` nests under the
unit it names, and `record set` with a new `parent` moves the unit's directory.
"""

import os
from pathlib import Path

from runbook_cli import layout, store
from runbook_cli.call import (
    DATE,
    EXIT_NO,
    Call,
    Choice,
    Command,
    Items,
    Nullable,
    Open,
    Reason,
    Refusal,
    Shape,
    Spec,
    Text,
    malformed,
)

TEXT = Text()
NAME = Text(pattern=layout.NAME)
SOURCE = Text(choices=("said", "shown", "inferred"))
CHECK = Shape({"command": TEXT, "result": TEXT, "false_pass": TEXT})
WAIT = Shape({"unit": NAME, "needs": TEXT})
LABELLED = Shape({"label": TEXT, "text": TEXT})
EDIT = Shape({"path": TEXT, "symbol": TEXT, "change": TEXT})

CONTRACT_OPTIONAL: dict[str, Spec] = {
    "declared_in": TEXT,
    "language": TEXT,
    "statement": TEXT,
    "data": TEXT,
    "open_detail": TEXT,
    "relied_on_by": TEXT,
    "change": Text(choices=("stays", "becomes")),
}
UNIT_OPTIONAL: dict[str, Spec] = {
    "parent": NAME,
    "provides": Items(TEXT),
    "consumes": Items(TEXT),
    "waits": Items(WAIT),
    "makes_true": TEXT,
    "behaviors": Items(TEXT),
    "owes": TEXT,
    "known_in_advance": TEXT,
    "delegates": TEXT,
    "settle": TEXT,
    "further": Items(LABELLED),
    "repository": TEXT,
    "edits": Items(EDIT),
    "test_first": TEXT,
    "check": TEXT,
    "commit": TEXT,
}

# Per kind: the required fields at add, the optional ones, and the status a record starts at.
KINDS: dict[str, tuple[dict[str, Spec], dict[str, Spec], str | None]] = {
    "intent": ({"text": TEXT}, {}, "open"),
    "story": ({"text": TEXT, "done_when": TEXT}, {"check": CHECK}, None),
    "size": (
        {
            "question": Text(choices=("repos", "sessions", "isolation")),
            "answer": TEXT,
            "fact": TEXT,
        },
        {},
        None,
    ),
    "tool": ({"job": TEXT, "text": TEXT}, {}, None),
    "decision": (
        {"text": TEXT, "source": SOURCE},
        {"status": Text(choices=("open", "confirmed")), "where": TEXT},
        "open",
    ),
    "known": ({"text": TEXT, "source": TEXT}, {"read_on": Text(pattern=DATE)}, None),
    "assumed": ({"text": TEXT, "evidence": TEXT}, {}, None),
    "must-verify": ({"text": TEXT, "check": TEXT}, {}, "open"),
    "must-determine": ({"text": TEXT}, {}, "open"),
    "contract": (
        {"name": TEXT, "status": Text(choices=("open", "fixed")), "boundary": TEXT},
        CONTRACT_OPTIONAL,
        None,
    ),
    "unit": ({"name": NAME, "changes": TEXT, "owns": Items(TEXT, 1)}, UNIT_OPTIONAL, None),
    "side": ({"text": TEXT}, {}, "running"),
}

ADD = Choice(
    "kind",
    {
        kind: Shape({"kind": Text(), **required}, optional)
        for kind, (required, optional, _) in KINDS.items()
    },
)

# Per kind: the fields `record set` may change.
SETTABLE: dict[str, dict[str, Spec]] = {
    "intent": {"text": TEXT},
    "must-determine": {"text": TEXT},
    "side": {"text": TEXT},
    "story": {"text": TEXT, "done_when": TEXT, "check": CHECK},
    "size": {"answer": TEXT, "fact": TEXT},
    "tool": {"job": TEXT, "text": TEXT},
    "decision": {"text": TEXT, "source": SOURCE, "where": TEXT},
    "known": {"text": TEXT, "source": TEXT, "read_on": Text(pattern=DATE)},
    "assumed": {"text": TEXT, "evidence": TEXT},
    "must-verify": {"text": TEXT, "check": TEXT},
    "contract": {"boundary": TEXT, **CONTRACT_OPTIONAL},
    "unit": {"changes": TEXT, "owns": Items(TEXT, 1), **UNIT_OPTIONAL, "parent": Nullable(NAME)},
}

STATUSES = {
    "intent": ("open", "confirmed"),
    "decision": ("open", "confirmed"),
    "contract": ("open", "fixed"),
    "must-verify": ("open", "checked"),
    "must-determine": ("open", "answered"),
    "side": ("running", "landed"),
}

# (kind, from, to): the evidence field the move requires, and that field's shape.
MOVES: dict[tuple[str, str, str], tuple[str, Shape] | None] = {
    ("intent", "open", "confirmed"): ("confirmed_by", Shape({"who": TEXT, "words": TEXT})),
    ("intent", "confirmed", "open"): None,
    ("decision", "open", "confirmed"): None,
    ("decision", "confirmed", "open"): None,
    ("contract", "open", "fixed"): None,
    ("contract", "fixed", "open"): None,
    ("must-verify", "open", "checked"): ("known", Shape({"text": TEXT, "source": TEXT})),
    ("must-determine", "open", "answered"): (
        "decision",
        Shape({"text": TEXT}, {"source": SOURCE, "where": TEXT}),
    ),
    ("side", "running", "landed"): ("commit", Shape({"sha": TEXT, "subject": TEXT})),
}
EVIDENCE = {"confirmed_by", "known", "decision", "commit"}

SIZE_ANSWERS = {"repos": ("one", "several"), "sessions": ("one", "several")}


def check_size_answer(question: str, answer: str) -> None:
    allowed = SIZE_ANSWERS.get(question)
    if allowed is not None and answer not in allowed:
        raise malformed(Reason.FIELD_INVALID, field="answer")


def command_add(call: Call) -> dict:
    data = dict(call.data)
    kind = data["kind"]
    if kind == "size":
        check_size_answer(data["question"], data["answer"])
    with store.change(call.runbook) as state:
        store.require_open(state)
        if kind in ("unit", "contract"):
            record_id = data.pop("name")
            if store.record(state, record_id) is not None:
                raise Refusal(Reason.ID_TAKEN, EXIT_NO, id=record_id)
        if kind == "unit" and "parent" in data:
            store.require_unit(state, data["parent"])
        if kind == "size":
            taken = next(
                (e for e in store.records(state, "size") if e["question"] == data["question"]),
                None,
            )
            if taken is not None:
                raise Refusal(Reason.SIZE_EXISTS, EXIT_NO, id=taken["id"])
        if kind not in ("unit", "contract"):
            record_id = store.next_id(state, kind)
        entry = {"kind": kind, "id": record_id}
        start = KINDS[kind][2]
        if start is not None and "status" not in data:
            entry["status"] = start
        if kind == "tool":
            entry["source"] = "found"
        if kind == "known" and "read_on" not in data:
            entry["read_on"] = store.today()
        entry.update({key: value for key, value in data.items() if key != "kind"})
        state["records"].append(entry)
        if kind == "unit":
            store.work(state, record_id)
    return {"id": record_id}


def check_set_fields(entry: dict, data: dict) -> tuple[dict, str | None, tuple[str, dict] | None]:
    """The field changes, the status asked for, and the evidence given, each checked for the kind."""
    kind = entry["kind"]
    settable = SETTABLE[kind]
    changes: dict = {}
    status = None
    evidence = None
    for name, value in data.items():
        if name == "id":
            continue
        if name == "status":
            if not isinstance(value, str) or value not in STATUSES.get(kind, ()):
                raise malformed(Reason.FIELD_INVALID, field="status")
            status = value
        elif name in EVIDENCE:
            evidence = (name, value)
        elif name in settable:
            changes[name] = settable[name].check(value, name)
        else:
            raise malformed(Reason.FIELD_UNKNOWN, field=name)
    if evidence is not None:
        move = MOVES.get((kind, entry.get("status"), status)) if status else None
        if move is None or move[0] != evidence[0]:
            raise malformed(Reason.FIELD_UNKNOWN, field=evidence[0])
        evidence = (evidence[0], move[1].check(evidence[1], evidence[0]))
    if kind == "size" and "answer" in changes:
        check_size_answer(entry["question"], changes["answer"])
    return changes, status, evidence


def move_status(state: dict, entry: dict, status: str, evidence: tuple[str, dict] | None) -> list:
    """Make the status move, storing or creating what it requires; return the ids created."""
    key = (entry["kind"], entry.get("status"), status)
    if key not in MOVES:
        raise Refusal(Reason.STATUS_MOVE_MADE, EXIT_NO, id=entry["id"], status=entry.get("status"))
    move = MOVES[key]
    if move is not None and evidence is None:
        raise malformed(Reason.FIELD_MISSING, field=move[0])
    entry["status"] = status
    created = []
    if key == ("intent", "confirmed", "open"):
        entry.pop("confirmed_by", None)
    elif evidence is not None and evidence[0] in ("confirmed_by", "commit"):
        entry[evidence[0]] = evidence[1]
    elif evidence is not None and evidence[0] == "known":
        known = {
            "kind": "known",
            "id": store.next_id(state, "known"),
            "text": evidence[1]["text"],
            "source": evidence[1]["source"],
            "read_on": store.today(),
        }
        state["records"].append(known)
        created.append(known["id"])
    elif evidence is not None and evidence[0] == "decision":
        decision = {
            "kind": "decision",
            "id": store.next_id(state, "decision"),
            "status": "confirmed",
            "text": evidence[1]["text"],
            "source": evidence[1].get("source", "said"),
        }
        if "where" in evidence[1]:
            decision["where"] = evidence[1]["where"]
        state["records"].append(decision)
        created.append(decision["id"])
    return created


def check_parent(state: dict, entry: dict, parent: str | None) -> None:
    if parent is None:
        return
    store.require_unit(state, parent)
    if parent == entry["id"] or parent in store.under(state, entry["id"]):
        raise Refusal(Reason.PARENT_CYCLE, EXIT_NO, id=entry["id"])


def move_directory(runbook: Path, old: str, new: str) -> None:
    source, target = runbook / old, runbook / new
    if old == new or not source.is_dir():
        return
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        os.rename(source, target)
    except OSError as error:
        raise Refusal(Reason.PATH_UNWRITABLE, 3, path=str(target)) from error


def command_set(call: Call) -> dict:
    data = call.data
    if len(data) == 1:
        raise malformed(Reason.FIELD_MISSING, field="status")
    with store.change(call.runbook) as state:
        store.require_open(state)
        entry = store.record(state, data["id"])
        if entry is None:
            raise Refusal(Reason.RECORD_MISSING, EXIT_NO, id=data["id"])
        changes, status, evidence = check_set_fields(entry, data)
        moving = "parent" in changes and changes["parent"] != entry.get("parent")
        if moving:
            check_parent(state, entry, changes["parent"])
        created = move_status(state, entry, status, evidence) if status else []
        old_dir = store.unit_dir(state, entry["id"]) if entry["kind"] == "unit" else None
        for name, value in changes.items():
            if name == "parent" and value is None:
                entry.pop("parent", None)
            else:
                entry[name] = value
        if moving:
            move_directory(call.runbook, old_dir, store.unit_dir(state, entry["id"]))
    return {"id": entry["id"], "status": entry.get("status"), "created": created}


def command_drop(call: Call) -> dict:
    record_id = call.data["id"]
    with store.change(call.runbook) as state:
        store.require_open(state)
        entry = store.record(state, record_id)
        if entry is None:
            raise Refusal(Reason.RECORD_MISSING, EXIT_NO, id=record_id)
        if entry["kind"] == "unit":
            held = store.children(state, record_id)
            if held:
                raise Refusal(Reason.UNIT_HAS_UNITS, EXIT_NO, unit=record_id, units=held)
            kept = store.work(state, record_id)
            if kept["notes"] or kept["context"] or kept["logs"] or kept["landing"]:
                raise Refusal(Reason.UNIT_HAS_FILES, EXIT_NO, unit=record_id)
            store.remove(call.runbook, store.unit_dir(state, record_id))
            del state["work"][record_id]
        state["records"].remove(entry)
    return {}


def command_list(call: Call) -> dict:
    return {"records": store.load(call.runbook)["records"]}


COMMANDS = [
    Command("record add", command_add, ADD),
    Command("record set", command_set, Open({"id": TEXT})),
    Command("record drop", command_drop, Shape({"id": TEXT})),
    Command("record list", command_list),
]
