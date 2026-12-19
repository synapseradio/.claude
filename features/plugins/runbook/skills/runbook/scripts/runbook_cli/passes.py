"""Planning passes: pass moves between them behind gates, next prints what the pass needs."""

import argparse
import re
from pathlib import Path

from runbook_cli import lint, waves
from runbook_cli.state import (
    EXIT_NO,
    EXIT_OK,
    EXIT_PATH,
    EXIT_USAGE,
    PASSES,
    REFERENCES,
    absolute,
    command,
    emit,
    enter_pass,
    fail,
    load,
    lock,
    of,
    plan_form,
    runbook_flag,
    worked_by,
    write,
)

# Each pass's Next arms in the order next takes them; align is reachable from every pass.
ARMS = {
    "align": ("size",),
    "size": ("gather",),
    "gather": ("settle", "size"),
    "settle": ("gather", "ask", "write"),
    "ask": ("write", "settle", "align"),
    "write": ("verify", "settle"),
    "verify": ("exit", "gather", "write"),
    "exit": (),
}
STAGE_MOVES = {
    "published": ("align", "settle"),
    "approved": ("settle",),
    "handed_back": ("settle",),
}
JUDGE = {
    "align": ["each story's subject is a person", "the confirming words are the user's own"],
    "size": ["each file a size answer routes has been read"],
    "gather": [
        "a unit or contract record changed since the last size write sends the pass to size"
    ],
    "settle": ["each contract states the data it passes"],
    "ask": ["each answer is written as a decision record"],
    "write": ["each bracket in plan.md is replaced with what it describes"],
    "verify": ["each contract is complete", "each reread source is current"],
    "exit": [],
}
# A size answer other than the single case routes its reference.
SIZE_ROUTES = {
    "repos": ("one repository", "several-repositories"),
    "sessions": ("one session", "several-sessions"),
    "subplans": ("one plan", "subplans"),
}
WAITS = re.compile(r"answer:(user|caller)|delegate:(.+)|mission:(.+)|subplans", re.DOTALL)


def none_open(state: dict, kind: str, met: list[str], unmet: list[str]) -> None:
    open_lines = of(state, kind, "open")
    unmet += [f"{line['id']}: {kind} still open" for line in open_lines]
    if not open_lines:
        met.append(f"no open {kind} record")


def some_open(state: dict, kind: str, met: list[str], unmet: list[str]) -> None:
    open_lines = of(state, kind, "open")
    met += [f"{line['id']}: {kind} open" for line in open_lines]
    if not open_lines:
        unmet.append(f"no open {kind} record")


def lint_gate(runbook: Path, met: list[str], unmet: list[str]) -> None:
    result = lint.run(runbook)
    if result["ok"]:
        met.append("lint passes")
    unmet += [
        f"lint check {p['check']}: {p['file']}:{p['line']}: {p['message']}"
        for p in result["problems"]
    ]


def align_gate(state: dict, met: list[str], unmet: list[str]) -> None:
    confirmed = of(state, "intent", "confirmed")
    met += [f"{line['id']}: intent confirmed" for line in confirmed]
    if not confirmed:
        open_intents = [f"{line['id']}: intent still open" for line in of(state, "intent")]
        unmet += open_intents or ["no intent record"]
    stories = of(state, "story")
    if stories:
        met.append(f"{len(stories)} story records")
    else:
        unmet.append("no story record")


def size_gate(state: dict, met: list[str], unmet: list[str]) -> None:
    for question in ("repos", "sessions", "subplans"):
        lines = [line for line in of(state, "size") if line["question"] == question]
        if lines:
            met.append(f"{lines[0]['id']}: size {question} answered")
        else:
            unmet.append(f"no size record for {question}")


def gather_gate(state: dict, met: list[str], unmet: list[str]) -> None:
    unmet += [f"{line['id']}: assumed record remains" for line in of(state, "assumed")]
    none_open(state, "must-verify", met, unmet)
    decided = worked_by(state)
    if decided == "undecided":
        unmet.append("no unit record")
        return
    met.append(f"worked by {decided}")
    if decided == "coordinator" and not unmet:
        result = waves.compute(state)
        if result["ok"]:
            met.append("waves hold")
        unmet += [f"waves: {problem}" for problem in result["problems"]]


def gate(state: dict, runbook: Path, start: str, target: str) -> tuple[list[str], list[str]] | None:
    """The conditions a move computes, as (met, unmet), or None for a move that computes none."""
    met: list[str] = []
    unmet: list[str] = []
    match (start, target):
        case ("align", "size"):
            align_gate(state, met, unmet)
        case ("size", "gather"):
            size_gate(state, met, unmet)
        case ("gather", "settle"):
            gather_gate(state, met, unmet)
        case ("settle", "gather"):
            some_open(state, "must-verify", met, unmet)
        case ("settle", "ask"):
            some_open(state, "must-determine", met, unmet)
        case ("settle", "write"):
            none_open(state, "must-verify", met, unmet)
            none_open(state, "must-determine", met, unmet)
        case ("ask", "write"):
            none_open(state, "must-determine", met, unmet)
        case ("write", "verify") | ("verify", "exit"):
            lint_gate(runbook, met, unmet)
        case _:
            return None
    return met, unmet


def parse_waits(state: dict, value: str | None) -> dict:
    if value is None or value == "nothing":
        return {"on": "nothing"}
    match = WAITS.fullmatch(value)
    if not match:
        fail(
            EXIT_USAGE,
            f"--waits: '{value}' is not one of nothing, answer:user, answer:caller, "
            "delegate:NOTE, mission:LINE, subplans",
        )
    asker, note, line = match.groups()
    if asker:
        lines = [record["id"] for record in of(state, "must-determine", "open")]
        return {"on": "answer", "from": asker, "lines": lines}
    if note:
        return {"on": "delegate", "note": note}
    if line:
        if not any(record["id"] == line for record in state["readiness"]):
            fail(EXIT_USAGE, f"--waits: no record '{line}' for the mission; name a side record")
        return {"on": "mission", "line": line}
    names = [entry["name"] for entry in state["subplans"] if entry.get("status") == "out"]
    return {"on": "subplans", "names": names}


def legal_moves(state: dict) -> list[str]:
    planning = state["planning"]
    if planning["stage"] != "planning":
        return list(STAGE_MOVES.get(planning["stage"], ()))
    current = planning["pass"]
    return sorted({*ARMS[current], "align", current}, key=PASSES.index)


def refuse(unmet: list[str], legal: list[str]) -> int:
    emit({"refused": True, "unmet": unmet, "legal": legal})
    return EXIT_NO


def command_pass(args: argparse.Namespace) -> int:
    runbook = absolute(args.runbook)
    target = args.to
    with lock(runbook):
        state = load(runbook)
        planning = state["planning"]
        stage = planning["stage"]
        start = planning["pass"] if stage == "planning" else stage
        legal = legal_moves(state)
        waits = parse_waits(state, args.waits)
        if args.reopen and stage != "approved":
            fail(EXIT_USAGE, "--reopen: applies only to an approved plan; drop it")
        if target not in legal or (target == start and args.waits is None):
            hint = f" (to stay at {start}, pass --waits)" if target == start else ""
            return refuse([f"no move from {start} to {target}{hint}"], legal)
        if stage == "approved" and not args.reopen:
            return refuse(["a change after approval needs --reopen"], legal)
        if stage == "planning" and target != start:
            _, unmet = gate(state, runbook, start, target) or ([], [])
            if unmet:
                return refuse(unmet, legal)
        if stage == "approved" and state["run"]["state"] == "not_started":
            state["run"] = {"state": "not_approved"}
        enter_pass(state, target, waits)
        write(runbook, state)
    emit({"from": start, "to": target, "waits": waits})
    return EXIT_OK


def size_routed(state: dict) -> list[str]:
    """The references whose size answer is other than the single case."""
    names = []
    for line in of(state, "size"):
        route = SIZE_ROUTES.get(line["question"])
        if route and line["answer"].strip().lower() != route[0]:
            names.append(route[1])
    return names


def whole(names: list[str]) -> list[dict]:
    return [{"name": name, "section": None} for name in names]


def sections(names: list[str], heading: str) -> list[dict]:
    return [{"name": name, "section": heading} for name in names]


def reads(state: dict, current: str) -> list[dict]:
    """The route table of design 2.5 as the plan's Amendments change it."""
    by_size = size_routed(state)
    two_units = len(of(state, "unit")) >= 2
    by_units = ["several-units", "workers", "lanes"] if two_units else []
    match current:
        case "align":
            return whole(["writing-user-stories"])
        case "size":
            return whole(by_size)
        case "gather":
            tools = ["tool-leverage"] if of(state, "tool") else []
            return whole(["several-units", *by_units[1:], *tools]) + sections(by_size, "Gather")
        case "write":
            decided = worked_by(state)
            examples = []
            if decided != "undecided":
                lean = plan_form(decided, bool(state["subplans"])) == "lean"
                examples = ["example-lean-plan" if lean else "example-coordinated-plan"]
            return whole(["plan-lines", *examples]) + sections(by_units + by_size, "Write")
        case "verify":
            return sections(by_units + by_size, "Verify")
    return []


def reference_text(entry: dict) -> str:
    path = REFERENCES / f"{entry['name']}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        fail(EXIT_PATH, f"{path}: cannot read ({error.strerror}); check the plugin's references")
    heading = entry["section"]
    if heading is None:
        return text
    found = re.search(rf"^## {re.escape(heading)}\n.*?(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    if not found:
        fail(EXIT_PATH, f"{path}: no '## {heading}' section; check the plugin's references")
    return found.group(0)


def planning_needs(state: dict, runbook: Path, current: str) -> dict:
    met: list[str] = []
    unmet: list[str] = []
    next_arm = None
    for arm in ARMS[current]:
        computed = gate(state, runbook, current, arm)
        if computed is None:
            continue
        arm_met, arm_unmet = computed
        if not arm_unmet:
            met, unmet, next_arm = arm_met, [], arm
            break
        if not met and not unmet:
            met, unmet = arm_met, arm_unmet
    return {
        "pass": current, "waits": state["planning"]["waits"], "met": met, "unmet": unmet,
        "judge": JUDGE[current], "next_arm": next_arm, "read": reads(state, current),
    }  # fmt: skip


def command_next(args: argparse.Namespace) -> int:
    runbook = absolute(args.runbook)
    state = load(runbook)
    planning = state["planning"]
    if planning["stage"] == "planning":
        payload = planning_needs(state, runbook, planning["pass"])
    else:
        read = whole(["hand-over"]) if planning["stage"] == "approved" else []
        payload = {
            "pass": None, "stage": planning["stage"], "waits": None, "met": [], "unmet": [],
            "judge": [], "next_arm": None, "read": read,
        }  # fmt: skip
    text = "" if args.names_only else "\n".join(map(reference_text, payload["read"]))
    emit(payload, text)
    return EXIT_NO if payload["unmet"] else EXIT_OK


def register(commands: argparse._SubParsersAction) -> None:
    move = command(commands, "pass", "move to another planning pass behind its gate")
    runbook_flag(move)
    move.add_argument("--to", required=True, choices=PASSES, help="the pass to move to")
    move.add_argument(
        "--waits",
        help="what the pass waits on: nothing, answer:user, answer:caller, delegate:NOTE, "
        "mission:LINE, or subplans",
    )
    move.add_argument("--reopen", action="store_true", help="reopen an approved plan at settle")
    move.set_defaults(run=command_pass)

    needs = command(commands, "next", "print what the current pass needs")
    runbook_flag(needs)
    needs.add_argument(
        "--names-only", action="store_true", help="print the JSON line without the reference text"
    )
    needs.set_defaults(run=command_next)
