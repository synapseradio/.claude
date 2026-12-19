"""Commands after approval: handover, run start, finish and stop, log, and land.

A run's facts live in `state.json`: `run` holds the run's state and its workers,
`events` the run log, and `landings` one record per worker. Every write goes
through `state.update`, which regenerates the log view; a refusal raises before
the write, so a refused command changes nothing.
"""

import argparse
import re
from pathlib import Path
from typing import NoReturn

from runbook_cli import lint, state, waves
from runbook_cli.state import EXIT_OK, EXIT_PATH

LIVE = ("running", "finishing")
WAVE_KINDS = ("wave-start", "wave-end", "spawn")
SHA = re.compile(r"[0-9a-f]{7,64}")
BLOCKED = "blocked:"
LANDED = "landed"
NO_REPORT = "no report"
RECORD_REPOSITORY = "`runbook tools --repo PATH --runbook DIR`"


def refuse(reason: str, **fields: object) -> NoReturn:
    raise state.Refusal({"refused": True, "reason": reason, **fields})


def runbook_of(args: argparse.Namespace) -> Path:
    runbook = state.absolute(args.runbook)
    if not runbook.is_dir():
        state.fail(EXIT_PATH, f"--runbook: {runbook} is not a directory; pass a run book directory")
    return runbook


def event(current: dict, kind: str, **fields: object) -> int:
    """Append an event written by the run's owner and return its 1-based number."""
    current["events"].append(
        {"at": state.now(), "by": current["run"].get("by", "runbook"), "kind": kind, **fields}
    )
    return len(current["events"])


def need_live(current: dict) -> dict:
    run = current["run"]
    if run["state"] not in LIVE:
        refuse(f"the run is {run['state']}, not running", run=run)
    return run


def command_handover(args: argparse.Namespace) -> int:
    runbook = runbook_of(args)
    current = state.load_or_none(runbook)
    if current is not None and current["planning"]["stage"] != "approved":
        refuse(
            "the plan is not approved; run `runbook approve` first",
            stage=current["planning"]["stage"],
        )
    report = state.run_book_status(runbook)
    paths = {
        "plan": report["plan"],
        "worker_files": report["worker_files"],
        "design_artifacts": report["design_artifacts"],
        "other_artifacts": report["other_artifacts"],
        "logs": sorted(str(path) for path in (runbook / "logs").glob("*") if path.is_file()),
        "subplans": nested_runbooks(report["subplans"]),
    }
    head = {
        "runbook": str(runbook),
        "plan": report["plan"],
        "worked_by": report["worked_by"],
        "paths": paths,
    }
    parts = [summary(current)] if current is not None else []
    parts += [artifact_text(path) for path in report["design_artifacts"]]
    state.emit(head, "\n".join(parts))
    return EXIT_OK


def nested_runbooks(reports: list[dict]) -> list[dict]:
    listed = []
    for report in reports:
        listed.append(
            {
                "runbook": report["runbook"],
                "plan": report["plan"],
                "worker_files": report["worker_files"],
                "design_artifacts": report["design_artifacts"],
            }
        )
        listed += nested_runbooks(report["subplans"])
    return listed


def summary(current: dict) -> str:
    lines = ["## Planning state", ""]
    for line in current["readiness"]:
        kind = line["kind"]
        if kind == "intent":
            lines.append(f"- intent ({line['status']}): {line['text']}")
        elif kind == "story":
            lines.append(f"- story {line['id']}: {line['text']} | done when: {line['done_when']}")
        elif kind == "unit":
            owns = ", ".join(line["owns"]) or "nothing"
            lines.append(f"- unit {line['id']}: {line['changes']} | owns: {owns}")
        elif kind == "contract":
            lines.append(f"- contract {line['id']} ({line['status']}): {line['boundary']}")
    waves = current["waves"]
    if waves:
        for number, names in enumerate(waves["waves"], start=1):
            lines.append(f"- wave {number}: {', '.join(names)}")
    return "\n".join(lines) + "\n"


def artifact_text(path: str) -> str:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError, UnicodeDecodeError:
        text = "(unreadable or missing)\n"
    return f"## Design artifact: {path}\n\n{text}"


def approved_above(current: dict) -> bool:
    """Whether a handed-back subplan sits under an approved plan, at any depth."""
    while current["planning"]["stage"] == "handed_back":
        above = state.load_or_none(Path(current["parent"]))
        if above is None:
            return False
        current = above
    return current["planning"]["stage"] == "approved"


@state.verdict
def command_run_start(args: argparse.Namespace) -> int:
    runbook = runbook_of(args)
    with state.update(runbook) as current:
        run = current["run"]
        ready = run["state"] == "not_started" or (
            run["state"] == "not_approved" and approved_above(current)
        )
        if not ready:
            refuse(f"the run is {run['state']}, not not_started", run=run)
        current["waves"] = waves.stored(current)
        current["run"] = {
            "state": "running",
            "by": run.get("by") or state.worked_by(current),
            "wave": 1,
            "workers": [],
        }
        event(current, "run-start", plan=str(runbook / state.PLAN_FILE), wave=1)
        report = {"run": current["run"], "waves": current["waves"]}
    state.emit(report)
    return EXIT_OK


def unchecked_stories(current: dict) -> list[str]:
    """Story ids whose newest check event is missing or not passed."""
    result_of = {
        item["story"]: item["result"] for item in current["events"] if item["kind"] == "check"
    }
    return [
        line["id"]
        for line in current["readiness"]
        if line["kind"] == "story" and result_of.get(line["id"]) != "passed"
    ]


@state.verdict
def command_run_finish(args: argparse.Namespace) -> int:
    with state.update(runbook_of(args)) as current:
        run = need_live(current)
        if run["state"] != "finishing":
            refuse(f"wave {run['wave']} has not ended; log its wave-end first", run=run)
        unchecked = unchecked_stories(current)
        if unchecked:
            refuse("a Done-when has no passing check event", run=run, unchecked_done_when=unchecked)
        current["run"] = {"state": "done", "by": run["by"], "at": state.now()}
        event(current, "note", text="run finished")
        report = {"run": current["run"], "unchecked_done_when": []}
    state.emit(report)
    return EXIT_OK


@state.verdict
def command_run_stop(args: argparse.Namespace) -> int:
    with state.update(runbook_of(args)) as current:
        run = current["run"]
        if run["state"] in ("not_approved", "done", "stopped"):
            refuse(f"the run is {run['state']} and cannot be stopped", run=run)
        current["run"] = {
            "state": "stopped",
            "by": run["by"],
            "reason": args.reason,
            "at": state.now(),
        }
        event(current, "note", text=f"run stopped: {args.reason}")
        report = {"run": current["run"], "unchecked_done_when": unchecked_stories(current)}
    state.emit(report)
    return EXIT_OK


def holdings(runbook: Path, current: dict) -> dict[str, list[str]]:
    """Each worker's unit names: from its worker file, or the subplan it owns by the Roster."""
    held: dict[str, list[str]] = {}
    for entry in current["files"]:
        if entry["units"] and entry["kind"] != "researcher":
            held.setdefault(entry["reader"], []).extend(entry["units"])
    for entry in current["subplans"]:
        name = entry["name"]
        owner = lint.subplan_owner(runbook, name) or entry.get("owner") or name
        held.setdefault(owner, []).append(name)
    return held


def owned_paths(current: dict, names: list[str]) -> list[str]:
    units = {line["id"]: line for line in state.of(current, "unit")}
    return [path for name in dict.fromkeys(names) if name in units for path in units[name]["owns"]]


def spawn_event(runbook: Path, current: dict, run: dict, args: argparse.Namespace) -> dict:
    prior = next((w for w in run["workers"] if w["roster"] == args.worker), None)
    if prior is not None and (
        prior["status"] not in ("blocked", "failed") or prior["attempt"] == 2
    ):
        refuse(
            f"{args.worker} is {prior['status']} on attempt {prior['attempt']}; "
            "only a blocked or failed first attempt gets a second",
            worker=prior,
        )
    held = holdings(runbook, current)
    mine = owned_paths(current, held.get(args.worker, []))
    for other in run["workers"]:
        if other["status"] != "running" or other["roster"] == args.worker:
            continue
        for path in owned_paths(current, held.get(other["roster"], [])):
            clash = next((own for own in mine if state.overlap(own, path)), None)
            if clash is not None:
                refuse(
                    f"{args.worker} and {other['roster']} both own {clash.partition('#')[0]}",
                    path=clash.partition("#")[0],
                    worker=args.worker,
                    other_worker=other["roster"],
                )
    record = {
        "roster": args.worker,
        "agent_type": args.agent_type,
        "agent_id": args.agent_id,
        "attempt": 1 if prior is None else 2,
        "status": "running",
    }
    run["workers"] = [w for w in run["workers"] if w["roster"] != args.worker] + [record]
    event(
        current, "spawn", worker=args.worker, agent_type=args.agent_type,
        agent_id=args.agent_id, model=args.model, effort=args.effort,
    )  # fmt: skip
    return record


def is_researcher(current: dict, worker: str) -> bool:
    return any(
        entry["reader"] == worker and entry["kind"] == "researcher" for entry in current["files"]
    )


def report_event(current: dict, run: dict, args: argparse.Namespace) -> None:
    worker = next((w for w in run["workers"] if w["roster"] == args.worker), None)
    if worker is None or worker["status"] not in ("running", "blocked"):
        status = "not spawned" if worker is None else worker["status"]
        refuse(f"{args.worker} is {status}, not running or blocked", worker=args.worker)
    first = args.first_line.strip()
    worker.pop("question", None)
    if first.startswith(BLOCKED):
        worker["status"] = "blocked"
        worker["question"] = first.removeprefix(BLOCKED).strip()
    elif first.startswith(LANDED):
        worker["status"] = "running"
    elif first != NO_REPORT and is_researcher(current, args.worker):
        worker["status"] = "answered"
    else:
        worker["status"] = "failed"
        worker["reason"] = first
    event(current, "report", worker=args.worker, first_line=args.first_line)


def awaited(runbook: Path, current: dict, run: dict) -> list[str]:
    """The workers whose landing, and the other agents whose report, the wave still waits on."""
    ended = {unit for wave in current["waves"]["waves"][: run["wave"]] for unit in wave}
    landed = {entry["worker"] for entry in current["landings"]}
    held = holdings(runbook, current)
    waiting = [
        worker for worker, units in held.items() if ended & set(units) and worker not in landed
    ]
    return waiting + [
        worker["roster"]
        for worker in run["workers"]
        if worker["roster"] not in held and worker["status"] in ("running", "blocked")
    ]


def wave_event(runbook: Path, current: dict, run: dict, args: argparse.Namespace) -> None:
    if args.wave != run["wave"] or (args.kind == "wave-start" and args.wave == 1):
        refuse(
            f"{args.kind} {args.wave} does not match the run's wave {run['wave']}"
            + ("; wave 1 starts with `run start`" if args.kind == "wave-start" else ""),
            run=run,
        )
    if args.kind == "wave-start":
        event(current, "wave-start", wave=args.wave)
        return
    if current["waves"] is None:
        current["waves"] = waves.stored(current)
    waiting = awaited(runbook, current, run)
    if waiting:
        refuse("a worker has not landed", run=run, not_landed=waiting)
    event(current, "wave-end", wave=args.wave)
    if run["wave"] >= len(current["waves"]["waves"]):
        current["run"] = {"state": "finishing", "by": run["by"]}
    else:
        run["wave"] += 1


def check_event(current: dict, args: argparse.Namespace) -> None:
    if args.story is not None and not any(
        line["kind"] == "story" and line["id"] == args.story for line in current["readiness"]
    ):
        state.fail(state.EXIT_USAGE, f"--story: {args.story} names no story line; pass a story id")
    event(
        current, "check", command=args.command, result=args.result, detail=args.detail,
        story=args.story,
    )  # fmt: skip


REQUIRED = {
    "wave-start": ("wave",),
    "wave-end": ("wave",),
    "spawn": ("worker", "agent_type", "agent_id", "model", "effort"),
    "report": ("worker", "first_line"),
    "question": ("mark", "text"),
    "answer": ("text",),
    "check": ("command", "result", "detail"),
    "note": ("text",),
}


@state.verdict
def command_log(args: argparse.Namespace) -> int:
    missing = [name for name in REQUIRED[args.kind] if getattr(args, name) is None]
    if missing:
        flags = ", ".join("--" + name.replace("_", "-") for name in missing)
        state.fail(state.EXIT_USAGE, f"{flags}: required with --kind {args.kind}")
    runbook = runbook_of(args)
    with state.update(runbook) as current:
        run = need_live(current)
        if args.kind in WAVE_KINDS and run["state"] != "running":
            refuse(f"{args.kind} needs a running run, not {run['state']}", run=run)
        if args.kind == "spawn":
            spawn_event(runbook, current, run, args)
        elif args.kind == "report":
            report_event(current, run, args)
        elif args.kind in ("wave-start", "wave-end"):
            wave_event(runbook, current, run, args)
        elif args.kind == "check":
            check_event(current, args)
        elif args.kind == "question":
            event(current, "question", mark=args.mark, worker=args.worker, text=args.text)
        else:
            event(current, args.kind, text=args.text)
        report = {"event": len(current["events"]), "run": current["run"]}
    state.emit(report)
    return EXIT_OK


def is_ancestor(cwd: Path, older: str, newer: str) -> bool:
    return state.git_output(cwd, "merge-base", "--is-ancestor", older, newer) is not None


def rebase_value(text: str) -> str | dict:
    if text in ("none", "clean"):
        return text
    kind, _, files = text.partition(":")
    names = [name for name in files.split(",") if name]
    if kind == "resolved" and names:
        return {"resolved": names}
    message = f"{text!r} is not none, clean, or resolved:FILE,..."
    raise argparse.ArgumentTypeError(message)


def sha_value(text: str) -> str:
    if not SHA.fullmatch(text):
        message = f"{text!r} is not a commit SHA of 7 to 64 hex digits"
        raise argparse.ArgumentTypeError(message)
    return text


def resolves(primary: str, name: str) -> bool:
    return state.git_output(Path(primary), "rev-parse", "--verify", "--quiet", name) is not None


def landing_repository(repos: list[dict], args: argparse.Namespace) -> dict:
    """The first recorded repository that holds both commits."""
    if not repos:
        refuse(f"the run book records no repository; record one with {RECORD_REPOSITORY}")
    for sha in (args.base, args.landed):
        holding = [repo for repo in repos if resolves(repo["primary"], f"{sha}^{{commit}}")]
        if not holding:
            places = ", ".join(repo["primary"] for repo in repos)
            refuse(
                f"{sha} is not a commit in {places}; where it sits in another repository, "
                f"record that one with {RECORD_REPOSITORY}",
                sha=sha,
            )
        repos = holding
    return repos[0]


def landing_record(repo: dict, args: argparse.Namespace) -> dict:
    primary = repo["primary"]
    checkout = Path(primary)
    if not repo["trunk"]:
        refuse(
            f"{repo['root']} was on no branch when it was recorded; check out its trunk there "
            f"and run {RECORD_REPOSITORY}"
        )
    if not resolves(primary, f"refs/heads/{repo['trunk']}"):
        refuse(f"the trunk {repo['trunk']} is not a branch of {primary}")
    if not is_ancestor(checkout, args.landed, repo["trunk"]):
        refuse(f"{args.landed} is not on the trunk {repo['trunk']}", landed_sha=args.landed)
    if not is_ancestor(checkout, args.base, args.landed):
        refuse(f"{args.base} is not an ancestor of {args.landed}", base_sha=args.base)
    record = {
        "worker": args.worker,
        "base_sha": args.base,
        "landed_sha": args.landed,
        "range": f"{args.base}..{args.landed}",
        "diff": f"git -C {primary} diff {args.base}..{args.landed}",
        "subject": state.git_output(checkout, "log", "-1", "--format=%s", args.landed) or "",
    }
    if args.branch is not None:
        record["branch"] = args.branch
    if args.rebase is not None:
        record["rebase"] = args.rebase
    return record


@state.verdict
def command_land(args: argparse.Namespace) -> int:
    with state.update(runbook_of(args)) as current:
        if any(entry["worker"] == args.worker for entry in current["landings"]):
            refuse(f"{args.worker} already has a landing record")
        record = landing_record(landing_repository(state.repositories(current), args), args)
        number = len(current["landings"])
        current["landings"].append(record)
        run = current["run"]
        for worker in run.get("workers", []):
            if worker["roster"] == args.worker:
                worker.pop("question", None)
                worker.pop("reason", None)
                worker.update(status="landed", landing=number)
        event(current, "landed", landing=number)
    state.emit(record)
    return EXIT_OK


def register(commands: argparse._SubParsersAction) -> None:
    handover = state.command(commands, "handover", "print what the session hands the coordinator")
    state.runbook_flag(handover)
    handover.set_defaults(run=state.verdict(command_handover))

    run = state.command(commands, "run", "start, finish, or stop the plan run")
    nested = run.add_subparsers(dest="run_command", required=True, metavar="SUBCOMMAND")
    start = state.command(nested, "start", "open wave 1 of an approved plan and log run-start")
    finish = state.command(
        nested, "finish", "close the run once every story's Done-when has a passing check event"
    )
    stop = state.command(nested, "stop", "stop the run, whatever its state but done")
    for parser, handler in ((start, command_run_start), (finish, command_run_finish)):
        state.runbook_flag(parser)
        parser.set_defaults(run=handler)
    state.runbook_flag(stop)
    stop.add_argument("--reason", required=True, help="why the run stops")
    stop.set_defaults(run=command_run_stop)

    log = state.command(commands, "log", "append one event to the run log")
    state.runbook_flag(log)
    log.add_argument("--kind", required=True, choices=tuple(REQUIRED), help="the event's kind")
    log.add_argument("--wave", type=int, help="wave-start, wave-end: the wave's number")
    log.add_argument(
        "--worker", help="spawn, report: the worker's Roster name; question: its source"
    )
    log.add_argument("--agent-type", help="spawn: the agent type the spawn used")
    log.add_argument("--agent-id", help="spawn: the agent ID the spawn returned")
    log.add_argument("--model", help="spawn: the model the spawn used")
    log.add_argument("--effort", help="spawn: the effort the spawn used")
    log.add_argument(
        "--first-line", help="report: the report's first line as written, or 'no report'"
    )
    log.add_argument("--mark", choices=("[^?]", "[!?]"), help="question: the question's mark")
    log.add_argument("--text", help="question, answer, note: the event's text")
    log.add_argument("--command", help="check: the command that ran")
    log.add_argument("--result", choices=("passed", "failed"), help="check: the command's result")
    log.add_argument("--detail", help="check: the output line that decided the result")
    log.add_argument("--story", help="check: the id of the story the check covers")
    log.set_defaults(run=command_log)

    land = state.command(commands, "land", "record one worker's landing on the trunk")
    state.runbook_flag(land)
    land.add_argument("--worker", required=True, help="the worker's Roster name")
    land.add_argument(
        "--base", required=True, type=sha_value, help="the SHA the change starts from"
    )
    land.add_argument("--landed", required=True, type=sha_value, help="the SHA on the trunk")
    land.add_argument("--branch", help="the worker's branch, where the setup gave it one")
    land.add_argument(
        "--rebase", type=rebase_value, help="none, clean, or resolved:FILE,... as the report states"
    )
    land.set_defaults(run=command_land)
