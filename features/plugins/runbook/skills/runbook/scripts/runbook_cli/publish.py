"""`publish` and `approve`: `command-line.md` sections 3.9 and 3.10.

`publish` records the sha256 of the rendered `plan.md` and, as `held_sha256`,
of the `unit.md` of every unit that holds units, and copies `plan.md` to the
plan-mode file. `approve` compares both files and the held units' files with
those hashes, reads no verdict, and opens the run.
"""

import os
from pathlib import Path

from runbook_cli import layout, render, store, validate
from runbook_cli.call import (
    EXIT_NO,
    EXIT_PATH,
    Call,
    Command,
    Reason,
    Refusal,
    Shape,
    Text,
    malformed,
)
from runbook_cli.validate import MachineReason


def require_nothing_open(state: dict) -> None:
    found = [
        entry["id"]
        for entry in state["records"]
        if entry["kind"] in ("must-verify", "must-determine") and entry.get("status") == "open"
    ]
    if found:
        raise Refusal(MachineReason.OPEN_RECORDS, EXIT_NO, records=found)


def copy_plan(path: Path, plan: bytes) -> None:
    """Write `plan` to the plan-mode file where it holds other bytes, and read the copy back."""
    if store.file_sha256(path) == store.sha256_hex(plan):
        return
    try:
        path.write_bytes(plan)
        copied = path.read_bytes()
    except OSError as error:
        raise Refusal(Reason.PATH_UNWRITABLE, EXIT_PATH, path=str(path)) from error
    if copied != plan:
        raise Refusal(Reason.PATH_UNWRITABLE, EXIT_PATH, path=str(path))


def command_publish(call: Call) -> dict:
    path = Path(call.data["plan_mode_file"])
    if not path.is_absolute():
        raise malformed(Reason.FIELD_INVALID, field="plan_mode_file")
    path = Path(os.path.normpath(path))
    with store.change(call.runbook) as state:
        planning = state["planning"]
        stage = planning["stage"]
        at_exit = stage == "planning" and planning["pass"] == "exit"
        if not (at_exit or stage == "published"):
            fields = {"stage": stage, "pass": planning["pass"] if stage == "planning" else None}
            raise Refusal(MachineReason.NOT_AT_EXIT, EXIT_NO, **fields)
        require_nothing_open(state)
        problems = validate.problems(state)
        if problems:
            raise Refusal(MachineReason.VALIDATION_PROBLEMS, EXIT_NO, problems=problems)
        planning["stage"] = "published"
        rendered = render.files(call.runbook, state)
        plan = rendered[layout.PLAN].encode()
        held = store.held_files(state)
        held_sha256 = (
            store.sha256_hex(b"".join(rendered[relative].encode() for relative in held))
            if held
            else None
        )
        copy_plan(path, plan)
        planning["published"] = {
            "plan_mode_file": str(path),
            "sha256": store.sha256_hex(plan),
            "held_sha256": held_sha256,
        }
    return {"sha256": store.sha256_hex(plan), "held_sha256": held_sha256}


def command_approve(call: Call) -> dict:
    with store.change(call.runbook) as state:
        stage = store.stage(state)
        if stage != "published":
            raise Refusal(MachineReason.NOT_PUBLISHED, EXIT_NO, stage=stage)
        published = state["planning"]["published"]
        if (
            store.plan_sha256(call.runbook) != published["sha256"]
            or store.held_sha256(call.runbook, state) != published["held_sha256"]
        ):
            raise Refusal(MachineReason.PLAN_CHANGED, EXIT_NO)
        mode_file = published["plan_mode_file"]
        if store.file_sha256(Path(mode_file)) != published["sha256"]:
            raise Refusal(MachineReason.PLAN_MODE_FILE_CHANGED, EXIT_NO, path=mode_file)
        require_nothing_open(state)
        if not store.records(state, "unit"):
            raise Refusal(Reason.NO_UNIT, EXIT_NO)
        state["planning"]["stage"] = "approved"
        state["run"] = {"state": "not_started"}
    return {"worked_by": store.worked_by(state)}


COMMANDS = [
    Command("publish", command_publish, Shape({"plan_mode_file": Text()})),
    Command("approve", command_approve),
]
