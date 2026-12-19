"""`validate`: whether the stored data fills every part its plan's form requires, and agrees.

`command-line.md` section 3.8 names each problem's `code` and fields. The
requirements come from sections 3.2, 3.11, 3.16, and 3.17. Every check that
reads waves reads the order `waves.compute` gives for the records as they
stand.

`MachineReason` holds the reasons the planning commands refuse with beyond
`call.Reason`.
"""

from enum import StrEnum
from itertools import combinations

from runbook_cli import store, waves
from runbook_cli.call import EXIT_NO, Call, Command, Refusal


class MachineReason(StrEnum):
    """The reasons `pass move`, `validate`, `publish`, `approve`, and `reopen` refuse with."""

    GATE_UNMET = "gate_unmet"
    MOVE_NOT_LEGAL = "move_not_legal"
    NOT_AT_EXIT = "not_at_exit"
    NOT_CLOSED = "not_closed"
    NOT_PUBLISHED = "not_published"
    OPEN_RECORDS = "open_records"
    PLAN_CHANGED = "plan_changed"
    PLAN_MODE_FILE_CHANGED = "plan_mode_file_changed"
    RUN_LIVE = "run_live"
    VALIDATION_PROBLEMS = "validation_problems"


ASSIGNED_ROLES = ("worker", "integrator")
ALWAYS_PLAN = ("title", "goal", "tooling", "constraints", "suite")
BRIEF_PLAN = ("early_stops", "starting_state", "perspective", "task", "invitations")
LANE_FIELDS = ("lane", "base", "workspace", "isolation_rules", "landing_steps")


def unset(value: object) -> bool:
    return value is None or value in ("", [], {})


def plan_problems(state: dict, form: str, worked_by: str) -> list[dict]:
    plan = state["plan"]
    required = list(ALWAYS_PLAN)
    required += ["branch"] if form == "lean" else list(BRIEF_PLAN)
    if not store.records(state, "contract"):
        required.append("contracts_none")
    if worked_by == "coordinator":
        required += ["coordinator_agent_type", "finish"]
    if store.size_answer(state, "sessions") == "several":
        required.append("sessions")
    return [
        {"code": "plan_field_missing", "field": name} for name in required if unset(plan.get(name))
    ]


def required_record_fields(state: dict, entry: dict, form: str) -> list[str]:
    """The fields `validate` requires of one record, as sections 3.2 and 3.11 state them."""
    kind = entry["kind"]
    brief = form == "brief"
    lean = form == "lean"
    if kind == "story":
        return ["check"]
    if kind == "decision":
        return ["where"] if brief else []
    if kind == "contract":
        fields = ["declared_in", "statement"]
        fields += ["data"] if brief else ["relied_on_by", "change"]
        return fields + (["open_detail"] if entry["status"] == "open" else [])
    if kind != "unit":
        return []
    fields = ["makes_true"] if brief else []
    if not store.is_leaf(state, entry["id"]):
        return fields
    if brief:
        fields += ["behaviors", "owes", "settle"]
    fields.append("known_in_advance")
    if store.size_answer(state, "repos") == "several":
        fields.append("repository")
    if lean:
        fields += ["edits", "test_first", "check", "commit"]
    return fields


def record_problems(state: dict, form: str) -> list[dict]:
    return [
        {"code": "record_field_missing", "id": entry["id"], "field": name}
        for entry in state["records"]
        for name in required_record_fields(state, entry, form)
        if unset(entry.get(name))
    ]


def required_worker_fields(state: dict, entry: dict) -> list[str]:
    if entry["role"] == "researcher":
        return ["summary", "question", "consumed_by"]
    fields = ["summary", "checks", "hook_runs"]
    if unset(entry.get("lane")):
        fields.append("commit_rule")
    isolation = store.size_answer(state, "isolation")
    if isolation is not None and isolation != "one-at-a-time":
        fields += list(LANE_FIELDS)
    return fields


def worker_problems(state: dict) -> list[dict]:
    problems = [
        {"code": "worker_field_missing", "worker": entry["name"], "field": name}
        for entry in store.workers(state)
        for name in required_worker_fields(state, entry)
        if unset(entry.get(name))
    ]
    problems += [
        {"code": "consumer_unknown", "worker": entry["name"], "unit": entry["consumed_by"]}
        for entry in store.workers(state, "researcher")
        if not unset(entry.get("consumed_by")) and store.unit(state, entry["consumed_by"]) is None
    ]
    return problems


def holders(state: dict, leaf: str) -> list[str]:
    """The names of the assigned workers that hold `leaf`, each counted once."""
    return [
        entry["name"]
        for entry in store.workers(state)
        if entry["role"] in ASSIGNED_ROLES and store.holds(state, entry, leaf)
    ]


def holding_problems(state: dict, worked_by: str) -> list[dict]:
    problems: list[dict] = []
    for leaf in store.leaves(state):
        named = holders(state, leaf)
        if not named and worked_by == "coordinator" and store.landing(state, leaf) is None:
            problems.append({"code": "unit_without_worker", "unit": leaf})
        if len(named) > 1:
            problems.append({"code": "unit_in_several_workers", "unit": leaf, "workers": named})
    return problems


def covers(parent_entry: str, entry: str) -> bool:
    """Whether a parent's `owns` entry holds a held unit's entry: the same, or the whole path."""
    return parent_entry in (entry, entry.partition("#")[0])


def owns_problems(state: dict) -> list[dict]:
    problems: list[dict] = []
    for entry in store.records(state, "unit"):
        parent = store.unit(state, entry.get("parent") or "")
        if parent is None:
            continue
        problems += [
            {"code": "owns_outside_parent", "unit": entry["id"], "path": path}
            for path in entry["owns"]
            if not any(covers(theirs, path) for theirs in parent["owns"])
        ]
    return problems


def session_problems(state: dict) -> list[dict]:
    sessions = state["plan"].get("sessions") or []
    problems = [
        {"code": "session_unit_unknown", "session": session["name"], "unit": name}
        for session in sessions
        for name in session["units"]
        if store.unit(state, name) is None
    ]
    if store.size_answer(state, "sessions") == "several":
        problems += [
            {"code": "unit_without_session", "unit": leaf}
            for leaf in store.leaves(state)
            if not any(
                set(session["units"]) & set(store.chain(state, leaf)) for session in sessions
            )
        ]
    return problems


def repository_problems(state: dict) -> list[dict]:
    if store.size_answer(state, "repos") != "several":
        return []
    blocks = {entry["root"] for entry in state["plan"].get("repositories") or []}
    return [
        {"code": "repository_block_missing", "root": repository["root"]}
        for repository in store.repositories(state)
        if repository["root"] not in blocks
    ]


def wave_step_problems(state: dict, order: list[list[str]], worked_by: str) -> list[dict]:
    if worked_by != "coordinator":
        return []
    numbers = set(range(1, len(order) + 1))
    stepped = {entry["wave"] for entry in state["plan"].get("waves") or []}
    problems = [{"code": "wave_steps_missing", "wave": n} for n in sorted(numbers - stepped)]
    problems += [{"code": "wave_steps_unknown", "wave": n} for n in sorted(stepped - numbers)]
    return problems


def file_overlap(mine: list[str], theirs: list[str]) -> list[str]:
    """The file paths two `owns` lists share, regions set aside."""
    paths = {entry.partition("#")[0] for entry in mine}
    return sorted(paths & {entry.partition("#")[0] for entry in theirs})


def wave_problems(state: dict, order: list[list[str]]) -> list[dict]:
    problems: list[dict] = []
    owner = {leaf: holders(state, leaf) for members in order for leaf in members}
    isolation = store.size_answer(state, "isolation")
    for number, members in enumerate(order, start=1):
        held = sorted({name for leaf in members for name in owner[leaf]})
        if len(held) > 1 and (isolation is None or isolation == "one-at-a-time"):
            problems.append({"code": "isolation_unnamed", "wave": number, "workers": len(held)})
        for first, second in combinations(members, 2):
            pair = sorted({*owner[first], *owner[second]})
            if len(pair) < 2 or set(owner[first]) == set(owner[second]):
                continue
            problems += [
                {"code": "wave_paths_overlap", "wave": number, "workers": pair, "path": path}
                for path in file_overlap(
                    store.unit(state, first)["owns"], store.unit(state, second)["owns"]
                )
            ]
    return problems


def waiting_problems(state: dict, order: list[list[str]]) -> list[dict]:
    wave = {leaf: number for number, members in enumerate(order, start=1) for leaf in members}
    open_contracts = {
        entry["id"] for entry in store.records(state, "contract") if entry["status"] == "open"
    }
    waits = waves.leaf_waits(state, store.leaves(state), open_contracts)
    problems: list[dict] = []
    for entry in store.workers(state):
        if entry["role"] not in ASSIGNED_ROLES:
            continue
        held = [leaf for leaf in store.held_leaves(state, entry) if leaf in wave]
        if not held:
            continue
        earliest = min(wave[leaf] for leaf in held)
        for leaf in held:
            if wave[leaf] == earliest:
                continue
            problems += [
                {
                    "code": "worker_waits_on_other",
                    "worker": entry["name"],
                    "unit": leaf,
                    "waits_on": other,
                }
                for other in sorted(waits[leaf])
                if entry["name"] not in holders(state, other) and holders(state, other)
            ]
    return problems


def problems(state: dict) -> list[dict]:
    """Every validation problem of the stored data, each `{"code", ...}` as section 3.8 names it."""
    form = store.form(state)
    worked_by = store.worked_by(state)
    found = plan_problems(state, form, worked_by)
    found += record_problems(state, form)
    found += worker_problems(state)
    found += holding_problems(state, worked_by)
    found += owns_problems(state)
    found += session_problems(state)
    found += repository_problems(state)
    if not store.records(state, "unit"):
        return found
    result, waves_found = waves.compute(state)
    found += [{"code": "waves_problem", "problem": problem} for problem in waves_found]
    if waves_found:
        return found
    order = result["waves"]
    found += wave_step_problems(state, order, worked_by)
    found += wave_problems(state, order)
    found += waiting_problems(state, order)
    return found


def command_validate(call: Call) -> dict:
    found = problems(store.load(call.runbook))
    if found:
        raise Refusal(MachineReason.VALIDATION_PROBLEMS, EXIT_NO, problems=found)
    return {}


COMMANDS = [Command("validate", command_validate)]
