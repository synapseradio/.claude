"""The files commands, with `open` and `status`.

`open` creates a run book where its home template resolves. `status` prints
where planning and the run stand and what the run book holds. The plan, the
workers, a unit's notes, and the handoff notes are stored as JSON and rendered;
documents, context files, answers, and logs are free files the script stores
byte for byte at the paths `layout` derives from their names.
"""

import os
import re
from pathlib import Path

from runbook_cli import layout, store, tools
from runbook_cli.call import (
    DATE,
    EXIT_NO,
    EXIT_PATH,
    Boolean,
    Call,
    Choice,
    Command,
    Integer,
    Items,
    Reason,
    Refusal,
    Shape,
    Spec,
    Text,
    malformed,
)

TEXT = Text()
NAME = Text(pattern=layout.NAME)
CHECK = Shape({"command": TEXT, "result": TEXT})
DATED = Shape({"command": TEXT, "result": TEXT, "date": Text(pattern=DATE)})

DEFAULT_HOME = "{data}/runbooks/{project}/{plan}.runbook"
UNFILLED_HOME = "${user_config."
UNFILLED_DATA = "${CLAUDE_PLUGIN_DATA}"
TOKENS = ("data", "home", "project", "branch", "repo", "plan")
TOKEN = re.compile(r"\{([^{}]*)\}")

OPEN = Shape(
    {"name": Text(pattern=layout.PLAN_NAME), "directory": TEXT},
    {"home_template": Text(), "plugin_data": TEXT},
)


def git_common_holder(cwd: Path) -> Path | None:
    common = tools.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd)
    return Path(common).parent if common else None


def token_value(token: str, data: dict, cwd: Path) -> str:
    if token == "data":
        plugin_data = data.get("plugin_data")
        if plugin_data is None:
            raise malformed(Reason.FIELD_MISSING, field="plugin_data")
        if UNFILLED_DATA in plugin_data:
            raise malformed(Reason.FIELD_INVALID, field="plugin_data")
        return plugin_data
    if token == "home":
        return str(Path.home())
    if token == "project":
        name = (git_common_holder(cwd) or cwd).name
        return "-" + name[1:] if name.startswith(".") else name
    if token == "branch":
        return tools.run(["git", "branch", "--show-current"], cwd) or ""
    if token == "repo":
        holder = git_common_holder(cwd)
        if holder is None:
            raise malformed(Reason.FIELD_INVALID, field="home_template")
        return str(holder)
    return data["name"]


def resolve_home(data: dict, cwd: Path) -> Path:
    """The run book's absolute directory, from the home template and the call's fields."""
    template = data.get("home_template", "")
    if not template.strip() or UNFILLED_HOME in template:
        template = DEFAULT_HOME
    if any(token not in TOKENS for token in TOKEN.findall(template)):
        raise malformed(Reason.FIELD_INVALID, field="home_template")
    if template == "~" or template.startswith("~/"):
        template = str(Path.home()) + template[1:]
    segments = []
    for segment in template.split("/"):
        resolved = TOKEN.sub(lambda match: token_value(match.group(1), data, cwd), segment)
        if segment and not resolved and TOKEN.search(segment):
            continue
        segments.append(resolved)
    result = "/".join(segments)
    if not Path(result).is_absolute():
        raise malformed(Reason.FIELD_INVALID, field="home_template")
    return Path(result)


def command_open(call: Call) -> dict:
    cwd = Path(os.path.abspath(os.path.expanduser(call.data["directory"])))
    if not cwd.is_dir():
        raise malformed(Reason.FIELD_INVALID, field="directory")
    runbook = resolve_home(call.data, cwd)
    if (runbook / layout.STATE).exists():
        return {"runbook": str(runbook), "created": False}
    try:
        runbook.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise Refusal(Reason.PATH_UNWRITABLE, EXIT_PATH, path=str(runbook)) from error
    with store.locked(runbook):
        if (runbook / layout.STATE).exists():
            return {"runbook": str(runbook), "created": False}
        state = store.new_state(call.data["name"], str(cwd), tools.repository_of(cwd))
        store.save(runbook, state)
    return {"runbook": str(runbook), "created": True}


def absolute(runbook: Path, relative: str) -> str:
    return str(runbook / relative)


def published(runbook: Path, state: dict) -> dict | None:
    if store.stage(state) != "published":
        return None
    record = state["planning"].get("published") or {}
    mode_file = record.get("plan_mode_file")
    current = (
        store.plan_sha256(runbook) == record.get("sha256")
        and mode_file is not None
        and store.file_sha256(Path(mode_file)) == record.get("sha256")
        and store.held_sha256(runbook, state) == record.get("held_sha256")
    )
    return {"plan_mode_file": mode_file, "current": current}


def command_status(call: Call) -> dict:
    runbook = call.runbook
    state = store.load(runbook)
    planning = state["planning"]
    in_planning = planning["stage"] == "planning"
    units = []
    for entry in store.records(state, "unit"):
        name = entry["id"]
        kept = store.work(state, name)
        held_by = store.holder(state, name)
        units.append(
            {
                "name": name,
                "parent": entry.get("parent"),
                "units": store.children(state, name),
                "worker": held_by["name"] if held_by else None,
                "file": absolute(runbook, store.unit_file(state, name)),
                "context": kept["context"],
                "logs": kept["logs"],
                "landed": kept["landing"] is not None,
            }
        )
    return {
        "runbook": str(runbook),
        "stage": planning["stage"],
        "pass": planning["pass"] if in_planning else None,
        "wait": planning["wait"] if in_planning else None,
        "worked_by": store.worked_by(state),
        "form": store.form(state),
        "plan": absolute(runbook, layout.PLAN),
        "published": published(runbook, state),
        "run": state["run"],
        "units": units,
        "workers": [
            {
                "name": entry["name"],
                "role": entry["role"],
                "agent_type": entry["agent_type"],
                "model": entry["model"],
                "effort": entry["effort"],
                "units": entry.get("units", []),
            }
            for entry in state["workers"]
        ],
        "questions": [
            {
                "worker": entry["name"],
                "file": absolute(runbook, layout.question_file(entry["name"])),
                "answer": absolute(runbook, layout.answer_file(entry["name"]))
                if entry["name"] in state["answers"]
                else None,
            }
            for entry in store.workers(state, "researcher")
        ],
        "documents": [
            {"name": name, "file": absolute(runbook, layout.document_file(name))}
            for name in state["documents"]
        ],
        "handoffs": [
            {
                "session": entry["session"],
                "file": absolute(runbook, layout.handoff_file(entry["session"])),
            }
            for entry in state["handoffs"]
        ],
        "logs": state["logs"],
        "open": {
            "must_verify": [
                entry["id"]
                for entry in store.records(state, "must-verify")
                if entry["status"] == "open"
            ],
            "must_determine": [
                entry["id"]
                for entry in store.records(state, "must-determine")
                if entry["status"] == "open"
            ],
        },
    }


PLAN_FIELDS: dict[str, Spec] = {
    "title": TEXT,
    "goal": TEXT,
    "branch": TEXT,
    "glossary": Items(Shape({"term": TEXT, "meaning": TEXT})),
    "early_stops": TEXT,
    "starting_state": TEXT,
    "perspective": TEXT,
    "task": TEXT,
    "read_first": Items(Shape({"document": TEXT, "sections": TEXT})),
    "amendments": Items(TEXT),
    "unchanged_modules": Items(Shape({"name": TEXT, "path": TEXT})),
    "contracts_none": TEXT,
    "coordinator_agent_type": TEXT,
    "conventions": Items(TEXT),
    "messages": Items(Shape({"event": TEXT, "from": TEXT, "to": TEXT, "holds": TEXT})),
    "escalation_kinds": Items(TEXT),
    "waves": Items(
        Shape({"wave": Integer(), "before": TEXT, "create": Items(TEXT), "ends_when": TEXT})
    ),
    "finish": Shape({"on_trunk": TEXT, "simplify": Boolean(), "suites": Items(CHECK)}),
    "tooling": Items(DATED, 1),
    "constraints": TEXT,
    "invitations": TEXT,
    "suite": CHECK,
    "person_checks": Items(Shape({"steps": TEXT, "result": TEXT})),
    "repositories": Items(
        Shape(
            {
                "root": TEXT,
                "name": TEXT,
                "ships": TEXT,
                "reaches": TEXT,
                "rules": TEXT,
                "checks": Items(DATED),
            }
        )
    ),
    "sessions": Items(Shape({"name": NAME, "units": Items(NAME)})),
}


def command_plan_set(call: Call) -> dict:
    if not call.data:
        raise malformed(Reason.FIELD_MISSING, field="title")
    with store.change(call.runbook) as state:
        store.require_open(state)
        state["plan"].update(call.data)
    return {}


def plan_fields(state: dict) -> dict:
    return {name: state["plan"].get(name) for name in PLAN_FIELDS}


def command_plan_read(call: Call) -> dict:
    return {"plan": plan_fields(store.load(call.runbook))}


def plan_digest(state: dict) -> dict:
    plan = state["plan"]
    return {
        "glossary": plan.get("glossary", []),
        "constraints": plan.get("constraints"),
        "conventions": plan.get("conventions", []),
    }


COMMON = {
    "name": NAME,
    "role": TEXT,
    "agent_type": TEXT,
    "model": TEXT,
    "effort": TEXT,
    "work": TEXT,
}
ASSIGNED: dict[str, Spec] = {
    "summary": TEXT,
    "checks": CHECK,
    "hook_runs": TEXT,
    "commit_rule": TEXT,
    "skills": TEXT,
    "delegates": TEXT,
    "provisioning": TEXT,
    "lane": TEXT,
    "base": TEXT,
    "workspace": Items(TEXT),
    "isolation_rules": TEXT,
    "landing_steps": TEXT,
    "early_start": Shape({"wave": Integer(), "sync": TEXT}),
}
WORKER = Choice(
    "role",
    {
        "worker": Shape({**COMMON, "units": Items(NAME, 1)}, ASSIGNED),
        "integrator": Shape({**COMMON, "units": Items(NAME, 1)}, ASSIGNED),
        "researcher": Shape(
            {**COMMON, "wave": Integer()},
            {"summary": TEXT, "question": TEXT, "consumed_by": TEXT},
        ),
    },
)


def command_worker_set(call: Call) -> dict:
    data = call.data
    name = data["name"]
    with store.change(call.runbook) as state:
        store.require_open(state)
        for unit_name in data.get("units", []):
            store.require_unit(state, unit_name)
        stored = store.worker(state, name)
        if (
            stored is not None
            and stored["role"] == "researcher"
            and data["role"] != "researcher"
            and name in state["answers"]
        ):
            raise Refusal(Reason.WORKER_HAS_FILES, EXIT_NO, worker=name)
        if stored is None:
            state["workers"].append(data)
        else:
            state["workers"][state["workers"].index(stored)] = data
    researcher = data["role"] == "researcher"
    return {
        "created": stored is None,
        "file": absolute(call.runbook, layout.question_file(name)) if researcher else None,
    }


def command_worker_drop(call: Call) -> dict:
    name = call.data["name"]
    with store.change(call.runbook) as state:
        store.require_open(state)
        stored = store.worker(state, name)
        if stored is None:
            raise Refusal(Reason.WORKER_MISSING, EXIT_NO, worker=name)
        if name in state["answers"]:
            raise Refusal(Reason.WORKER_HAS_FILES, EXIT_NO, worker=name)
        state["workers"].remove(stored)
    return {}


def command_worker_read(call: Call) -> dict:
    runbook = call.runbook
    state = store.load(runbook)
    name = call.data["name"]
    stored = store.worker(state, name)
    if stored is None:
        raise Refusal(Reason.WORKER_MISSING, EXIT_NO, worker=name)
    researcher = stored["role"] == "researcher"
    return {
        "worker": stored,
        "holds": [] if researcher else store.held_leaves(state, stored),
        "plan": plan_digest(state),
        "file": absolute(runbook, layout.question_file(name)) if researcher else None,
        "answer": absolute(runbook, layout.answer_file(name))
        if researcher and name in state["answers"]
        else None,
        "runbook": str(runbook),
    }


def command_unit_read(call: Call) -> dict:
    runbook = call.runbook
    state = store.load(runbook)
    entry = store.require_unit(state, call.data["unit"])
    name = entry["id"]
    named = set(entry.get("provides", [])) | set(entry.get("consumes", []))
    held_by = store.holder(state, name)
    kept = store.work(state, name)
    return {
        "unit": entry,
        "ancestors": store.ancestors(state, name),
        "units": store.children(state, name),
        "worker": held_by,
        "contracts": [c for c in store.records(state, "contract") if c["id"] in named],
        "plan": plan_digest(state),
        "notes": kept["notes"],
        "context": kept["context"],
        "logs": kept["logs"],
        "landing": kept["landing"],
        "runbook": str(runbook),
        "file": absolute(runbook, store.unit_file(state, name)),
    }


def command_unit_note(call: Call) -> dict:
    with store.change(call.runbook) as state:
        name = store.require_unit(state, call.data["unit"])["id"]
        store.work(state, name)["notes"].append({"at": store.now(), "note": call.data["note"]})
    return {}


def put_free(runbook: Path, relative: str, body: bytes, names: list[str], name: str) -> dict:
    """Write one free file and keep its name in `names`; the response's `file` and `created`."""
    created = name not in names
    path = store.write(runbook, relative, body)
    if created:
        names.append(name)
    return {"file": str(path), "created": created}


def read_free(runbook: Path, relative: str) -> tuple[dict, bytes]:
    path = runbook / relative
    try:
        return {}, path.read_bytes()
    except OSError as error:
        raise Refusal(Reason.PATH_UNREADABLE, EXIT_PATH, path=str(path)) from error


def command_document_put(call: Call) -> dict:
    name = call.data["name"]
    if name == layout.READINESS_NAME:
        raise malformed(Reason.FIELD_INVALID, field="name")
    with store.change(call.runbook) as state:
        store.require_open(state)
        return put_free(
            call.runbook, layout.document_file(name), call.body, state["documents"], name
        )


def command_document_read(call: Call) -> tuple[dict, bytes]:
    state = store.load(call.runbook)
    name = call.data["name"]
    if name not in state["documents"]:
        raise Refusal(Reason.DOCUMENT_MISSING, EXIT_NO, name=name)
    return read_free(call.runbook, layout.document_file(name))


def command_context_put(call: Call) -> dict:
    with store.change(call.runbook) as state:
        unit_name = store.require_unit(state, call.data["unit"])["id"]
        relative = layout.context_file(store.chain(state, unit_name), call.data["name"])
        kept = store.work(state, unit_name)["context"]
        return put_free(call.runbook, relative, call.body, kept, call.data["name"])


def command_context_read(call: Call) -> tuple[dict, bytes]:
    state = store.load(call.runbook)
    unit_name = store.require_unit(state, call.data["unit"])["id"]
    name = call.data["name"]
    if name not in store.work(state, unit_name)["context"]:
        raise Refusal(Reason.CONTEXT_MISSING, EXIT_NO, unit=unit_name, name=name)
    return read_free(call.runbook, layout.context_file(store.chain(state, unit_name), name))


def require_researcher(state: dict, name: str) -> dict:
    stored = store.worker(state, name)
    if stored is None or stored["role"] != "researcher":
        raise Refusal(Reason.WORKER_MISSING, EXIT_NO, worker=name)
    return stored


def command_answer_put(call: Call) -> dict:
    name = call.data["worker"]
    with store.change(call.runbook) as state:
        require_researcher(state, name)
        return put_free(call.runbook, layout.answer_file(name), call.body, state["answers"], name)


def command_answer_read(call: Call) -> tuple[dict, bytes]:
    state = store.load(call.runbook)
    name = call.data["worker"]
    require_researcher(state, name)
    if name not in state["answers"]:
        raise Refusal(Reason.ANSWER_MISSING, EXIT_NO, worker=name)
    return read_free(call.runbook, layout.answer_file(name))


def command_log_put(call: Call) -> dict:
    data = call.data
    if "unit" not in data and data["name"] == layout.LOG_NAME:
        raise malformed(Reason.FIELD_INVALID, field="name")
    source = Path(data["source"])
    if not source.is_absolute():
        raise malformed(Reason.FIELD_INVALID, field="source")
    resolved = Path(os.path.realpath(source))
    if resolved.is_relative_to(Path(os.path.realpath(call.runbook))):
        raise malformed(Reason.FIELD_INVALID, field="source")
    with store.change(call.runbook) as state:
        if "unit" in data:
            unit_name = store.require_unit(state, data["unit"])["id"]
            relative = layout.unit_log_file(store.chain(state, unit_name), data["name"])
            names = store.work(state, unit_name)["logs"]
        else:
            relative = layout.log_file(data["name"])
            names = state["logs"]
        try:
            content = source.read_bytes()
        except OSError as error:
            raise Refusal(Reason.PATH_UNREADABLE, EXIT_PATH, path=str(source)) from error
        return put_free(call.runbook, relative, content, names, data["name"])


HANDOFF = Shape(
    {
        "session": NAME,
        "starts_at": TEXT,
        "landed": Items(Shape({"sha": TEXT, "subject": TEXT, "base": TEXT})),
        "state": TEXT,
        "waiting_on": TEXT,
        "learned": Items(TEXT),
        "changed": Items(TEXT),
        "open": Items(TEXT),
        "first_step": TEXT,
    }
)


def require_session(state: dict, session: str) -> None:
    sessions = state["plan"].get("sessions") or []
    if not any(entry["name"] == session for entry in sessions):
        raise Refusal(Reason.SESSION_MISSING, EXIT_NO, session=session)


def command_handoff_write(call: Call) -> dict:
    session = call.data["session"]
    with store.change(call.runbook) as state:
        require_session(state, session)
        state["handoffs"] = [e for e in state["handoffs"] if e["session"] != session]
        state["handoffs"].append(
            {"session": session, "written_on": store.today(), "note": call.data}
        )
    return {"file": absolute(call.runbook, layout.handoff_file(session))}


def command_handoff_read(call: Call) -> dict:
    state = store.load(call.runbook)
    session = call.data["session"]
    require_session(state, session)
    found = next((e for e in state["handoffs"] if e["session"] == session), None)
    if found is None:
        raise Refusal(Reason.HANDOFF_MISSING, EXIT_NO, session=session)
    return {"handoff": found["note"]}


UNIT = Shape({"unit": NAME})
FREE_NAME = Shape({"name": NAME})

COMMANDS = [
    Command("open", command_open, OPEN, runbook=False),
    Command("status", command_status),
    Command("plan set", command_plan_set, Shape({}, PLAN_FIELDS)),
    Command("plan read", command_plan_read),
    Command("worker set", command_worker_set, WORKER),
    Command("worker drop", command_worker_drop, Shape({"name": NAME})),
    Command("worker read", command_worker_read, Shape({"name": NAME})),
    Command("unit read", command_unit_read, UNIT),
    Command("unit note", command_unit_note, Shape({"unit": NAME, "note": TEXT})),
    Command("document put", command_document_put, FREE_NAME, body=True),
    Command("document read", command_document_read, FREE_NAME),
    Command("context put", command_context_put, Shape({"unit": NAME, "name": NAME}), body=True),
    Command("context read", command_context_read, Shape({"unit": NAME, "name": NAME})),
    Command("answer put", command_answer_put, Shape({"worker": NAME}), body=True),
    Command("answer read", command_answer_read, Shape({"worker": NAME})),
    Command("log put", command_log_put, Shape({"name": NAME, "source": TEXT}, {"unit": NAME})),
    Command("handoff write", command_handoff_write, HANDOFF),
    Command("handoff read", command_handoff_read, Shape({"session": NAME})),
]
