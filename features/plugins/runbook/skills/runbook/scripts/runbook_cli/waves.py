"""Waves of leaf units, computed from the unit and contract records, and the `waves` command.

A leaf starts one wave after the last leaf it waits on. It waits on what the
`waits` stored on it and on each of its ancestors name, a unit that holds units
standing for every leaf under it, and on the leaves that provide each open
contract it consumes. A fixed contract, one the plan states in full, makes no
wait. A unit that holds units is in no wave.
"""

from itertools import combinations, product

from runbook_cli import store
from runbook_cli.call import EXIT_NO, Call, Command, Reason, Refusal


def overlap(mine: str, theirs: str) -> bool:
    """Whether two owned entries, `path` or `path#region`, share a path and region."""
    path, _, region = mine.partition("#")
    other_path, _, other_region = theirs.partition("#")
    return path == other_path and not (region and other_region and region != other_region)


def named_problems(state: dict) -> list[dict]:
    units = {entry["id"] for entry in store.records(state, "unit")}
    contracts = {entry["id"] for entry in store.records(state, "contract")}
    problems: list[dict] = []
    for entry in store.records(state, "unit"):
        problems += [
            {"code": "wait_names_no_unit", "unit": entry["id"], "waits_on": wait["unit"]}
            for wait in entry.get("waits", [])
            if wait["unit"] not in units
        ]
        problems += [
            {"code": "contract_not_recorded", "unit": entry["id"], "contract": contract}
            for verb in ("provides", "consumes")
            for contract in entry.get(verb, [])
            if contract not in contracts
        ]
    return problems


def leaf_waits(state: dict, leaves: list[str], open_contracts: set[str]) -> dict[str, set[str]]:
    """Each leaf's waits: the leaves its own and its ancestors' waits cover, and open providers."""
    waits: dict[str, set[str]] = {}
    for leaf in leaves:
        named: set[str] = set()
        for holder in store.chain(state, leaf):
            for wait in store.unit(state, holder).get("waits", []):
                named.update(store.leaves_under(state, wait["unit"]))
        for contract in store.unit(state, leaf).get("consumes", []):
            if contract in open_contracts:
                named.update(
                    other
                    for other in leaves
                    if other != leaf and contract in store.unit(state, other).get("provides", [])
                )
        waits[leaf] = named
    return waits


def place(waits: dict[str, set[str]]) -> tuple[dict[str, int], list[str]]:
    """Give each leaf its wave; the leaves left over wait on each other in a cycle."""
    wave: dict[str, int] = {}
    left = set(waits)
    while True:
        ready = [leaf for leaf in left if all(wait in wave for wait in waits[leaf])]
        if not ready:
            break
        for leaf in ready:
            wave[leaf] = 1 + max((wave[wait] for wait in waits[leaf]), default=0)
        left -= set(ready)
    while True:
        behind = {leaf for leaf in left if not any(leaf in waits[other] for other in left)}
        if not behind:
            break
        left -= behind
    return wave, sorted(left)


def ordered(waits: dict[str, set[str]], first: str, second: str) -> bool:
    """Whether one of two leaves waits on the other, directly or through others."""

    def reaches(start: str, goal: str) -> bool:
        seen: set[str] = set()
        stack = [start]
        while stack:
            leaf = stack.pop()
            if leaf == goal:
                return True
            if leaf not in seen:
                seen.add(leaf)
                stack.extend(waits[leaf])
        return False

    return reaches(first, second) or reaches(second, first)


def shared_paths(
    state: dict, leaves: list[str], waits: dict[str, set[str]]
) -> tuple[dict[str, set[str]], list[dict]]:
    hotspots: dict[str, set[str]] = {}
    problems: list[dict] = []
    for first, second in combinations(leaves, 2):
        mine_owns = store.unit(state, first)["owns"]
        their_owns = store.unit(state, second)["owns"]
        for mine, theirs in product(mine_owns, their_owns):
            if not overlap(mine, theirs):
                continue
            path, _, region = mine.partition("#")
            if ordered(waits, first, second):
                hotspots.setdefault(path, set()).update((first, second))
            else:
                shown = mine if region == theirs.partition("#")[2] else path
                problems.append(
                    {"code": "path_owned_twice", "units": sorted((first, second)), "path": shown}
                )
    return hotspots, problems


def compute(state: dict) -> tuple[dict, list[dict]]:
    """The waves of the leaf units in `state`, and the problems that stop an order.

    The result holds `waves` (lists of leaf names), `widest`, `longest`,
    `open_contracts` (each `{"name", "frees"}`), and `hotspots` (each
    `{"path", "units"}`). Each problem is `{"code", ...}` with the codes
    `wait_names_no_unit`, `contract_not_recorded`, `units_cycle`, and
    `path_owned_twice`. The result is meaningful only where no problem is returned.
    """
    result: dict = {"waves": [], "widest": 0, "longest": 0, "open_contracts": [], "hotspots": []}
    problems = named_problems(state)
    if problems:
        return result, problems
    open_contracts = {
        entry["id"] for entry in store.records(state, "contract") if entry["status"] == "open"
    }
    leaves = store.leaves(state)
    waits = leaf_waits(state, leaves, open_contracts)
    wave, cycle = place(waits)
    if cycle:
        return result, [{"code": "units_cycle", "units": cycle}]
    depth = max(wave.values(), default=0)
    by_wave = [sorted(leaf for leaf in wave if wave[leaf] == n) for n in range(1, depth + 1)]
    result["waves"] = by_wave
    result["widest"] = max((len(members) for members in by_wave), default=0)
    result["longest"] = depth
    for contract in sorted(open_contracts):
        sooner, _ = place(leaf_waits(state, leaves, open_contracts - {contract}))
        frees = sorted(leaf for leaf in wave if sooner.get(leaf, wave[leaf]) < wave[leaf])
        result["open_contracts"].append({"name": contract, "frees": frees})
    hotspots, collisions = shared_paths(state, leaves, waits)
    result["hotspots"] = [
        {"path": path, "units": sorted(owners, key=lambda leaf: (wave[leaf], leaf))}
        for path, owners in sorted(hotspots.items())
    ]
    return result, collisions


def command_waves(call: Call) -> dict:
    with store.change(call.runbook) as state:
        if not store.records(state, "unit"):
            raise Refusal(Reason.NO_UNIT, EXIT_NO)
        result, problems = compute(state)
        if problems:
            raise Refusal(Reason.WAVES_PROBLEMS, EXIT_NO, problems=problems)
        state["waves"] = result
    return result


COMMANDS = [Command("waves", command_waves)]
