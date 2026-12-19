"""Waves computed from unit and contract records.

A unit starts one wave after the last unit it waits on. It waits on each unit
its waits name, and on the provider of each open contract it consumes. A fixed
contract, one the plan states in full, makes no wait. A unit record that stands
for a subplan is placed like any unit.
"""

import argparse
import json
from itertools import combinations, product
from pathlib import Path

from runbook_cli import state as run_state
from runbook_cli.state import EXIT_NO, EXIT_OK, EXIT_PATH, EXIT_USAGE, emit, fail

UNIT_KEYS = ("owns", "provides", "consumes", "waits")


def names(units: list[str]) -> str:
    return units[0] if len(units) == 1 else ", ".join(units[:-1]) + " and " + units[-1]


def parse_readiness(text: str) -> list[dict]:
    """The unit and contract records a readiness file's `- unit:` and `- contract:` lines state."""
    records: list[dict] = []
    for line in text.splitlines():
        if line.startswith("- contract:"):
            fields = run_state.split_fields(line[len("- contract:") :])
            records.append(
                {
                    "kind": "contract",
                    "id": fields[0],
                    "status": fields[1] if len(fields) > 1 else "",
                    "boundary": " | ".join(fields[2:]),
                }
            )
        elif line.startswith("- unit:"):
            fields = run_state.split_fields(line[len("- unit:") :])
            named = run_state.keyed(fields[1:])
            record: dict = {"kind": "unit", "id": fields[0], "changes": ""}
            for key in UNIT_KEYS:
                items = [item.split(" (")[0].strip() for item in named.get(key, "").split(",")]
                items = [item for item in items if item and item != "none"]
                record[key] = items
            record["waits"] = [{"unit": unit, "needs": ""} for unit in record["waits"]]
            records.append(record)
    return records


def all_waits(units: dict[str, dict], open_contracts: set[str]) -> dict[str, set[str]]:
    """Each unit's waits: the ones it names, and the providers of its open contracts."""
    waits = {unit: {wait["unit"] for wait in body["waits"]} for unit, body in units.items()}
    for unit, body in units.items():
        for contract in body["consumes"]:
            if contract in open_contracts:
                waits[unit].update(
                    other
                    for other in units
                    if other != unit and contract in units[other]["provides"]
                )
    return waits


def place(waits: dict[str, set[str]]) -> tuple[dict[str, int], list[str]]:
    """Give each unit its wave; the units left over wait on each other in a cycle."""
    wave: dict[str, int] = {}
    left = set(waits)
    while True:
        ready = [unit for unit in left if all(wait in wave for wait in waits[unit])]
        if not ready:
            break
        for unit in ready:
            wave[unit] = 1 + max((wave[wait] for wait in waits[unit]), default=0)
        left -= set(ready)
    while True:
        behind = {unit for unit in left if not any(unit in waits[other] for other in left)}
        if not behind:
            break
        left -= behind
    return wave, sorted(left)


def ordered(waits: dict[str, set[str]], first: str, second: str) -> bool:
    """Whether one of two units waits on the other, directly or through others."""

    def reaches(start: str, goal: str) -> bool:
        seen: set[str] = set()
        stack = [start]
        while stack:
            unit = stack.pop()
            if unit == goal:
                return True
            if unit not in seen:
                seen.add(unit)
                stack.extend(waits[unit])
        return False

    return reaches(first, second) or reaches(second, first)


def shared_paths(
    units: dict[str, dict], waits: dict[str, set[str]]
) -> tuple[dict[str, set[str]], list[str]]:
    hotspots: dict[str, set[str]] = {}
    problems = []
    for first, second in combinations(units, 2):
        for mine, theirs in product(units[first]["owns"], units[second]["owns"]):
            if not run_state.overlap(mine, theirs):
                continue
            path, _, region = mine.partition("#")
            other_region = theirs.partition("#")[2]
            if ordered(waits, first, second):
                hotspots.setdefault(path, set()).update((first, second))
            else:
                problems.append(
                    f"{first} and {second} both own {mine if region == other_region else path}"
                    " and neither waits on the other: name each unit's region,"
                    " or give the path to one unit"
                )
    return hotspots, problems


def named_problems(units: dict[str, dict], contracts: dict[str, str]) -> list[str]:
    problems = []
    for unit, body in units.items():
        problems.extend(
            f"{unit} waits on {wait['unit']}, which no unit line names"
            for wait in body["waits"]
            if wait["unit"] not in units
        )
        problems.extend(
            f"{unit} {verb} {contract}, which no contract line names"
            for verb in ("provides", "consumes")
            for contract in body[verb]
            if contract not in contracts
        )
    return problems


def compute(state: dict) -> dict:
    """Waves, hotspots, and ownership problems of the unit and contract records in `state`."""
    units: dict[str, dict] = {}
    contracts: dict[str, str] = {}
    problems: list[str] = []
    for record in state["readiness"]:
        if record["kind"] == "contract":
            if record["status"] not in ("fixed", "open"):
                problems.append(
                    f"contract {record['id']} is marked {record['status'] or 'nothing'},"
                    " neither fixed nor open"
                )
            contracts[record["id"]] = record["status"]
        elif record["kind"] == "unit":
            if record["id"] in units:
                problems.append(f"two unit lines are named {record['id']}")
            units[record["id"]] = record
    result: dict = {
        "ok": False,
        "waves": [],
        "widest": 0,
        "longest": 0,
        "open_contracts": [],
        "hotspots": [],
        "problems": problems,
    }
    problems.extend(named_problems(units, contracts))
    if problems:
        return result
    open_contracts = {name for name, status in contracts.items() if status == "open"}
    waits = all_waits(units, open_contracts)
    wave, cycle = place(waits)
    if cycle:
        problems.append(f"{names(cycle)} wait on each other in a cycle")
        return result
    depth = max(wave.values(), default=0)
    by_wave = [sorted(unit for unit in wave if wave[unit] == n) for n in range(1, depth + 1)]
    result["waves"] = by_wave
    result["widest"] = max((len(members) for members in by_wave), default=0)
    result["longest"] = depth
    for contract in sorted(open_contracts):
        sooner, _ = place(all_waits(units, open_contracts - {contract}))
        result["open_contracts"].append(
            {
                "name": contract,
                "frees": sorted(unit for unit in wave if sooner.get(unit, wave[unit]) < wave[unit]),
            }
        )
    hotspots, collisions = shared_paths(units, waits)
    problems.extend(collisions)
    result["hotspots"] = [
        {"path": path, "units": sorted(owners, key=lambda unit: (wave[unit], unit))}
        for path, owners in sorted(hotspots.items())
    ]
    result["ok"] = not problems
    return result


def units_sha256(state: dict) -> str:
    lines = [line for line in state["readiness"] if line["kind"] in ("unit", "contract")]
    return run_state.sha256_hex(json.dumps(lines, sort_keys=True).encode())


def stored(state: dict) -> dict:
    """The waves of the records in `state`, in the form its `waves` field holds."""
    return {"units_sha256": units_sha256(state), **compute(state)}


def finish(result: dict) -> int:
    emit(result)
    return EXIT_OK if result["ok"] else EXIT_NO


def command_waves(args: argparse.Namespace) -> int:
    if bool(args.readiness) == bool(args.runbook):
        fail(EXIT_USAGE, "give exactly one of --runbook DIR or --readiness FILE")
    if args.readiness:
        try:
            data = Path(args.readiness).read_bytes()
        except OSError as error:
            fail(EXIT_PATH, f"{args.readiness}: cannot read the readiness file ({error.strerror})")
        state = {"readiness": parse_readiness(run_state.decoded(data, args.readiness))}
    else:
        runbook = run_state.absolute(args.runbook)
        with run_state.update(runbook) as state:
            if not run_state.of(state, "unit"):
                fail(
                    EXIT_USAGE,
                    f'{runbook}: no unit record; add one with "runbook line add --kind unit"',
                )
            state["waves"] = stored(state)
            result = {key: value for key, value in state["waves"].items() if key != "units_sha256"}
        return finish(result)
    if not run_state.of(state, "unit"):
        fail(EXIT_USAGE, f"{args.readiness}: holds no line starting '- unit:'")
    return finish(compute(state))


def register(commands: argparse._SubParsersAction) -> None:
    parser = run_state.command(commands, "waves", "order the units into waves")
    parser.add_argument("--runbook", help="the run book whose unit and contract records to order")
    parser.add_argument(
        "--readiness", help="a legacy readiness file with unit and contract lines; reads no state"
    )
    parser.set_defaults(run=command_waves)
