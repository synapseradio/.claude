"""The run's commands: `command-line.md` sections 3.21, 3.22, and 3.24 to 3.29.

`state["run"]` holds the run. Before `run start` it is `{"state": "not_approved"}`
or `{"state": "not_started"}`. While running it also holds `wave` and `workers`,
one entry per spawned worker: `worker`, `agent_type`, `agent_id`, `attempt`,
`status`, and `question` or `reason` where a report stored one. Finishing keeps
`workers`; done and stopped keep neither, and stopped holds `why`. Each command
appends the one event section 1.5 names for it, from which `logs/coordinator-log.md`
is rendered. A landing is stored on its unit and outlives the run.
"""

import re
import subprocess

from runbook_cli import store, waves
from runbook_cli.call import (
    EXIT_NO,
    Call,
    Command,
    Integer,
    Items,
    Reason,
    Refusal,
    Shape,
    Text,
    malformed,
)

LIVE = ("running", "finishing")
STOPPABLE = ("not_started", "running", "finishing")
SHA = re.compile(r"[0-9a-fA-F]{7,64}")
BLOCKED = "blocked:"
LANDED = "landed"
NO_REPORT = "no report"
NOT_SPAWNED = "not_spawned"


def run_state(state: dict) -> str:
    return state["run"]["state"]


def require_live(state: dict) -> dict:
    run = state["run"]
    if run["state"] not in LIVE:
        raise Refusal(Reason.RUN_NOT_LIVE, EXIT_NO, run=run["state"])
    return run


def require_running(state: dict) -> dict:
    run = state["run"]
    if run["state"] != "running":
        raise Refusal(Reason.RUN_NOT_RUNNING, EXIT_NO, run=run["state"])
    return run


def entry_of(state: dict, name: str) -> dict | None:
    """The run's entry for the worker `name`, or None before its first spawn."""
    return next(
        (entry for entry in state["run"].get("workers", []) if entry["worker"] == name), None
    )


def all_landed(state: dict, worker: dict) -> bool:
    held = store.held_leaves(state, worker)
    return bool(held) and all(store.landing(state, leaf) is not None for leaf in held)


def status_of(state: dict, worker: dict) -> str:
    """The worker's status in this run: `landed` once every leaf it holds has a landing."""
    if all_landed(state, worker):
        return "landed"
    entry = entry_of(state, worker["name"])
    return entry["status"] if entry is not None else NOT_SPAWNED


def owned(state: dict, worker: dict) -> list[str]:
    return [
        path
        for leaf in store.held_leaves(state, worker)
        for path in store.unit(state, leaf)["owns"]
    ]


def command_run_start(call: Call) -> dict:
    with store.change(call.runbook) as state:
        if run_state(state) != "not_started":
            raise Refusal(Reason.RUN_NOT_STARTABLE, EXIT_NO, run=run_state(state))
        result, _ = waves.compute(state)
        state["waves"] = result
        state["run"] = {"state": "running", "wave": 1, "workers": []}
        store.append_event(state, "run-start", waves=result["waves"])
    return {"wave": 1, "waves": result["waves"]}


def command_run_check(call: Call) -> dict:
    data = call.data
    with store.change(call.runbook) as state:
        require_live(state)
        story = data.get("story")
        if story is not None:
            found = store.record(state, story)
            if found is None or found["kind"] != "story":
                raise Refusal(Reason.RECORD_MISSING, EXIT_NO, id=story)
        fields = {"story": story} if story is not None else {}
        store.append_event(
            state,
            "check",
            **fields,
            command=data["command"],
            result=data["result"],
            detail=data["detail"],
        )
    return {}


def command_wave_end(call: Call) -> dict:
    wave = call.data["wave"]
    with store.change(call.runbook) as state:
        run = require_running(state)
        if wave != run["wave"]:
            raise Refusal(Reason.WAVE_MISMATCH, EXIT_NO, wave=run["wave"])
        order = state["waves"]["waves"]
        due = {leaf for members in order[:wave] for leaf in members}
        units = [
            leaf
            for leaf in store.wave_order(state)
            if leaf in due
            and store.holder(state, leaf) is not None
            and store.landing(state, leaf) is None
        ]
        researchers = [
            entry["name"]
            for entry in store.workers(state, "researcher")
            if status_of(state, entry) in ("running", "blocked")
        ]
        if units or researchers:
            raise Refusal(Reason.UNITS_NOT_LANDED, EXIT_NO, units=units, workers=researchers)
        store.append_event(state, "wave-end", wave=wave)
        if wave < len(order):
            run["wave"] = wave + 1
            return {"run": "running", "wave": wave + 1}
        run.pop("wave")
        run["state"] = "finishing"
    return {"run": "finishing"}


def run_events(state: dict) -> list[dict]:
    """The events of the current run: those after its `run-start`."""
    starts = [index for index, event in enumerate(state["events"]) if event["kind"] == "run-start"]
    return state["events"][starts[-1] + 1 :] if starts else []


def unchecked(state: dict) -> list[str]:
    newest: dict[str, str] = {}
    for event in run_events(state):
        if event["kind"] == "check" and "story" in event:
            newest[event["story"]] = event["result"]
    return [
        entry["id"]
        for entry in store.records(state, "story")
        if newest.get(entry["id"]) != "passed"
    ]


def command_run_finish(call: Call) -> dict:
    with store.change(call.runbook) as state:
        run = state["run"]
        if run["state"] != "finishing":
            fields = {"wave": run["wave"]} if run["state"] == "running" else {}
            raise Refusal(Reason.RUN_NOT_FINISHING, EXIT_NO, run=run["state"], **fields)
        missing = unchecked(state)
        if missing:
            raise Refusal(Reason.STORIES_UNCHECKED, EXIT_NO, records=missing)
        state["run"] = {"state": "done"}
        store.append_event(state, "run-finish")
    return {}


def command_run_stop(call: Call) -> dict:
    why = call.data["why"]
    with store.change(call.runbook) as state:
        if run_state(state) not in STOPPABLE:
            raise Refusal(Reason.RUN_NOT_STOPPABLE, EXIT_NO, run=run_state(state))
        state["run"] = {"state": "stopped", "why": why}
        store.append_event(state, "run-stop", why=why)
    return {}


def overlap(state: dict, worker: dict) -> tuple[str, str] | None:
    """The first other worker reading running or blocked whose leaves own a path this one owns."""
    mine = owned(state, worker)
    for other in store.workers(state):
        if other["name"] == worker["name"] or status_of(state, other) not in ("running", "blocked"):
            continue
        for path in mine:
            if any(waves.overlap(path, theirs) for theirs in owned(state, other)):
                return other["name"], path
    return None


def command_worker_spawn(call: Call) -> dict:
    data = call.data
    name = data["worker"]
    with store.change(call.runbook) as state:
        run = require_running(state)
        worker = store.worker(state, name)
        if worker is None:
            raise Refusal(Reason.WORKER_MISSING, EXIT_NO, worker=name)
        status = status_of(state, worker)
        if status in ("running", "answered", "landed"):
            raise Refusal(Reason.WORKER_ACTIVE, EXIT_NO, worker=name, status=status)
        entry = entry_of(state, name)
        attempt = 1 if entry is None else entry["attempt"] + (status == "failed")
        if attempt > 2:
            raise Refusal(Reason.ATTEMPTS_SPENT, EXIT_NO, worker=name, status=status)
        found = overlap(state, worker)
        if found is not None:
            other, path = found
            raise Refusal(Reason.PATHS_OVERLAP, EXIT_NO, worker=name, other_worker=other, path=path)
        fresh = {
            "worker": name,
            "agent_type": data["agent_type"],
            "agent_id": data["agent_id"],
            "attempt": attempt,
            "status": "running",
        }
        if entry is None:
            run["workers"].append(fresh)
        else:
            entry.clear()
            entry.update(fresh)
        store.append_event(
            state,
            "spawn",
            worker=name,
            agent_type=data["agent_type"],
            agent_id=data["agent_id"],
            model=data["model"],
            effort=data["effort"],
            attempt=attempt,
        )
    return {"attempt": attempt}


def reported(first_line: str, researcher: bool) -> tuple[str, dict]:
    """The status a report's first line gives, and the field it stores."""
    line = first_line.strip()
    if line.startswith(BLOCKED):
        return "blocked", {"question": line.removeprefix(BLOCKED).strip()}
    if line.startswith(LANDED):
        return "running", {}
    if researcher and line != NO_REPORT:
        return "answered", {}
    return "failed", {"reason": line}


def command_worker_report(call: Call) -> dict:
    name = call.data["worker"]
    first_line = call.data["first_line"]
    with store.change(call.runbook) as state:
        require_live(state)
        worker = store.worker(state, name)
        status = status_of(state, worker) if worker is not None else NOT_SPAWNED
        entry = entry_of(state, name)
        if entry is None or status not in ("running", "blocked"):
            raise Refusal(Reason.WORKER_NOT_REPORTING, EXIT_NO, worker=name, status=status)
        new, stored = reported(first_line, worker["role"] == "researcher")
        entry.pop("question", None)
        entry.pop("reason", None)
        entry.update(status=new, **stored)
        store.append_event(state, "report", worker=name, first_line=first_line, status=new)
    return {"status": new}


def git(directory: str, *args: str) -> str | None:
    """A git command's standard output in `directory`, or None where it fails."""
    try:
        result = subprocess.run(
            ["git", "-C", directory, *args],
            capture_output=True,
            text=True,
            check=False,
            stdin=subprocess.DEVNULL,
        )
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def is_commit(repository: dict, sha: str) -> bool:
    return (
        git(repository["primary"], "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}")
        is not None
    )


def is_ancestor(repository: dict, older: str, newer: str) -> bool:
    return git(repository["primary"], "merge-base", "--is-ancestor", older, newer) is not None


def landing_repository(state: dict, base: str, landed: str) -> dict:
    """The first recorded repository holding both commits."""
    holding = store.repositories(state)
    if not holding:
        raise Refusal(Reason.NO_REPOSITORY, EXIT_NO)
    for sha in (base, landed):
        holding = [repository for repository in holding if is_commit(repository, sha)]
        if not holding:
            raise Refusal(Reason.COMMIT_UNKNOWN, EXIT_NO, sha=sha)
    return holding[0]


def check_rebase(data: dict) -> None:
    resolved = data.get("rebase") == "resolved"
    if resolved and "resolved_files" not in data:
        raise malformed(Reason.FIELD_MISSING, field="resolved_files")
    if not resolved and "resolved_files" in data:
        raise malformed(Reason.FIELD_INVALID, field="resolved_files")


def command_unit_land(call: Call) -> dict:
    data = call.data
    check_rebase(data)
    name, base, landed = data["unit"], data["base"], data["landed"]
    with store.change(call.runbook) as state:
        require_live(state)
        store.require_unit(state, name)
        held = store.children(state, name)
        if held:
            raise Refusal(Reason.UNIT_HAS_UNITS, EXIT_NO, unit=name, units=held)
        if store.landing(state, name) is not None:
            raise Refusal(Reason.ALREADY_LANDED, EXIT_NO, unit=name)
        repository = landing_repository(state, base, landed)
        trunk = repository["trunk"]
        if (
            not trunk
            or git(repository["primary"], "rev-parse", "--verify", "--quiet", f"refs/heads/{trunk}")
            is None
        ):
            raise Refusal(Reason.NO_TRUNK, EXIT_NO, root=repository["root"])
        if not is_ancestor(repository, landed, f"refs/heads/{trunk}"):
            raise Refusal(Reason.NOT_ON_TRUNK, EXIT_NO, sha=landed)
        if not is_ancestor(repository, base, landed):
            raise Refusal(Reason.BASE_NOT_ANCESTOR, EXIT_NO, sha=base)
        holder = store.holder(state, name)
        primary = repository["primary"]
        landing = {
            "unit": name,
            "worker": holder["name"] if holder is not None else None,
            "base_sha": base,
            "landed_sha": landed,
            "range": f"{base}..{landed}",
            "diff": f"git -C {primary} diff {base}..{landed}",
            "subject": git(primary, "log", "-1", "--format=%s", landed) or "",
        }
        landing.update(
            {key: data[key] for key in ("branch", "rebase", "resolved_files") if key in data}
        )
        store.set_landing(state, name, landing)
        if holder is not None and all_landed(state, holder):
            entry = entry_of(state, holder["name"])
            if entry is not None:
                entry.pop("question", None)
                entry.pop("reason", None)
                entry["status"] = "landed"
        store.append_event(state, "landed", unit=name, worker=landing["worker"], landed_sha=landed)
    return {"landing": landing}


SHA_TEXT = Text(pattern=SHA)
NAME = Text()

COMMANDS = [
    Command("run start", command_run_start),
    Command(
        "run check",
        command_run_check,
        Shape(
            {"command": NAME, "result": Text(choices=("passed", "failed")), "detail": NAME},
            {"story": NAME},
        ),
    ),
    Command("wave end", command_wave_end, Shape({"wave": Integer()})),
    Command("run finish", command_run_finish),
    Command("run stop", command_run_stop, Shape({"why": NAME})),
    Command(
        "worker spawn",
        command_worker_spawn,
        Shape(
            {"worker": NAME, "agent_type": NAME, "agent_id": NAME, "model": NAME, "effort": NAME}
        ),
    ),
    Command("worker report", command_worker_report, Shape({"worker": NAME, "first_line": NAME})),
    Command(
        "unit land",
        command_unit_land,
        Shape(
            {"unit": NAME, "base": SHA_TEXT, "landed": SHA_TEXT},
            {
                "branch": NAME,
                "rebase": Text(choices=("none", "clean", "resolved")),
                "resolved_files": Items(NAME, 1),
            },
        ),
    ),
]
