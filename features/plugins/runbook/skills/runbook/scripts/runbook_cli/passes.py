"""`pass move`, `wait set`, `wait clear`, and `reopen`: `command-line.md` sections 3.5 to 3.7.

`MOVES` is the move table of section 3.5: each legal `(from, to)` pair and the
gate conditions that must hold. A gate condition returns the `unmet` name, the
record ids, and the problems it fails with, or None where it holds. The script
holds no order among the moves and names no next one.
"""

from collections.abc import Callable

from runbook_cli import store, validate, waves
from runbook_cli.call import EXIT_NO, Call, Choice, Command, Reason, Refusal, Shape, Text
from runbook_cli.validate import MachineReason

PASSES = ("align", "size", "gather", "settle", "ask", "write", "verify", "exit")
PUBLISHED = "published"

Failure = tuple[str, list[str], list[dict]]
Condition = Callable[[dict], Failure | None]


def open_ids(state: dict, kind: str) -> list[str]:
    return [entry["id"] for entry in store.records(state, kind) if entry.get("status") == "open"]


def confirmed_intent(state: dict) -> Failure | None:
    if any(entry.get("status") == "confirmed" for entry in store.records(state, "intent")):
        return None
    return ("no_confirmed_intent", [], [])


def a_story(state: dict) -> Failure | None:
    return None if store.records(state, "story") else ("no_story", [], [])


def sizes_answered(state: dict) -> Failure | None:
    missing = [q for q in ("repos", "sessions") if store.size_answer(state, q) is None]
    return ("size_unanswered", missing, []) if missing else None


def no_assumed(state: dict) -> Failure | None:
    found = [entry["id"] for entry in store.records(state, "assumed")]
    return ("assumed_remains", found, []) if found else None


def no_open_must_verify(state: dict) -> Failure | None:
    found = open_ids(state, "must-verify")
    return ("must_verify_open", found, []) if found else None


def no_open_must_determine(state: dict) -> Failure | None:
    found = open_ids(state, "must-determine")
    return ("must_determine_open", found, []) if found else None


def a_unit(state: dict) -> Failure | None:
    return None if store.records(state, "unit") else ("no_unit", [], [])


def waves_hold(state: dict) -> Failure | None:
    if store.worked_by(state) != "coordinator":
        return None
    _, problems = waves.compute(state)
    return ("waves_problems", [], problems) if problems else None


def an_open_must_verify(state: dict) -> Failure | None:
    return None if open_ids(state, "must-verify") else ("no_open_must_verify", [], [])


def an_open_must_determine(state: dict) -> Failure | None:
    return None if open_ids(state, "must-determine") else ("no_open_must_determine", [], [])


def validates(state: dict) -> Failure | None:
    problems = validate.problems(state)
    return ("validation_problems", [], problems) if problems else None


NOTHING_OPEN: list[Condition] = [no_open_must_verify, no_open_must_determine]

MOVES: dict[tuple[str, str], list[Condition]] = {
    **{(start, "align"): [] for start in PASSES if start != "align"},
    ("align", "size"): [confirmed_intent, a_story],
    ("size", "gather"): [sizes_answered],
    ("gather", "size"): [],
    ("gather", "settle"): [no_assumed, no_open_must_verify, a_unit, waves_hold],
    ("settle", "gather"): [an_open_must_verify],
    ("settle", "ask"): [an_open_must_determine],
    ("settle", "write"): NOTHING_OPEN,
    ("ask", "write"): NOTHING_OPEN,
    ("ask", "settle"): [],
    ("write", "settle"): [],
    ("write", "verify"): [validates],
    ("verify", "gather"): [],
    ("verify", "write"): [],
    ("verify", "exit"): [validates],
    ("exit", "settle"): [],
    (PUBLISHED, "align"): [],
    (PUBLISHED, "settle"): [],
}


def command_move(call: Call) -> dict:
    to = call.data["to"]
    with store.change(call.runbook) as state:
        store.require_open(state)
        planning = state["planning"]
        start = PUBLISHED if planning["stage"] == PUBLISHED else planning["pass"]
        gate = MOVES.get((start, to))
        if gate is None:
            raise Refusal(MachineReason.MOVE_NOT_LEGAL, EXIT_NO, **{"from": start, "to": to})
        failures = [failure for condition in gate if (failure := condition(state)) is not None]
        if failures:
            raise Refusal(
                MachineReason.GATE_UNMET,
                EXIT_NO,
                unmet=[name for name, _, _ in failures],
                records=[record for _, records, _ in failures for record in records],
                problems=[problem for _, _, problems in failures for problem in problems],
            )
        if start == PUBLISHED:
            planning["stage"] = "planning"
            planning["published"] = None
        planning["pass"] = to
    return {"from": start, "to": to}


WAIT = Choice(
    "on",
    {
        "answer": Shape({"on": Text(), "from": Text(choices=("user", "caller"))}),
        "delegate": Shape({"on": Text(), "note": Text()}),
        "mission": Shape({"on": Text(), "record": Text()}),
    },
)


def command_wait_set(call: Call) -> dict:
    wait = dict(call.data)
    with store.change(call.runbook) as state:
        store.require_planning(state)
        if wait["on"] == "answer":
            wait["records"] = open_ids(state, "must-determine")
        if wait["on"] == "mission":
            found = store.record(state, wait["record"])
            if found is None or found["kind"] != "side":
                raise Refusal(Reason.RECORD_MISSING, EXIT_NO, id=wait["record"])
        state["planning"]["wait"] = wait
    return {"wait": wait}


def command_wait_clear(call: Call) -> dict:
    with store.change(call.runbook) as state:
        store.require_planning(state)
        state["planning"]["wait"] = {"on": "nothing"}
    return {"wait": {"on": "nothing"}}


def command_reopen(call: Call) -> dict:
    with store.change(call.runbook) as state:
        stage = store.stage(state)
        if stage != "approved":
            raise Refusal(MachineReason.NOT_CLOSED, EXIT_NO, stage=stage)
        run = state["run"]["state"]
        if run in ("running", "finishing"):
            raise Refusal(MachineReason.RUN_LIVE, EXIT_NO, run=run)
        state["planning"] = {
            "stage": "planning",
            "pass": "settle",
            "wait": {"on": "nothing"},
            "published": None,
        }
        if run == "not_started":
            state["run"] = {"state": "not_approved"}
    return {}


COMMANDS = [
    Command("pass move", command_move, Shape({"to": Text(choices=PASSES)})),
    Command("wait set", command_wait_set, WAIT),
    Command("wait clear", command_wait_clear),
    Command("reopen", command_reopen),
]
