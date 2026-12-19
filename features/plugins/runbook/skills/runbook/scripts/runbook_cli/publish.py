"""Publish a linted plan to the plan-mode file, check the copy, return a subplan, approve a plan."""

import argparse
from pathlib import Path

from runbook_cli import lint
from runbook_cli import state as st


def comparison(
    runbook: Path, target: Path, plan_bytes: bytes | None, *, read_target: bool = True
) -> dict:
    identical = (
        read_target
        and plan_bytes is not None
        and target.is_file()
        and plan_bytes == target.read_bytes()
    )
    return {
        "plan": str(runbook / st.PLAN_FILE),
        "published": str(target),
        "sha256": st.sha256_hex(plan_bytes) if plan_bytes is not None else None,
        "identical": identical,
    }


def at_exit(planning: dict) -> bool:
    return planning["stage"] == "planning" and planning["pass"] == "exit"


def refuse(payload: dict, unmet: list[str]) -> int:
    st.emit({**payload, "refused": True, "unmet": unmet})
    return st.EXIT_NO


def published(target: Path, sha256: str) -> dict:
    return {"stage": "published", "to": str(target), "sha256": sha256, "at": st.now()}


def command_publish(args: argparse.Namespace) -> int:
    runbook = st.absolute(args.runbook)
    target = st.absolute(args.to)
    plan = runbook / st.PLAN_FILE
    if not plan.is_file():
        st.fail(st.EXIT_USAGE, f"--runbook: {plan} does not exist; write it with runbook plan new")
    state = st.load_if_present(runbook)
    content = plan.read_bytes()
    checked = lint.run(runbook)
    report = {
        **comparison(runbook, target, content, read_target=False),
        "lint": {"ok": checked["ok"], "problems": checked["problems"]},
    }
    if not checked["ok"]:
        return refuse(report, ["lint"])
    planning = state["planning"] if state else None
    if planning and not (at_exit(planning) or planning["stage"] == "published"):
        return refuse(
            report, [f"the pass is {planning.get('pass', planning['stage'])}; publish runs at exit"]
        )
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    except OSError as error:
        st.fail(st.EXIT_PATH, f"{target}: cannot write ({error.strerror}); check --to")
    report = {**report, **comparison(runbook, target, content)}
    if state is not None and report["identical"]:
        with st.update(runbook) as current:
            current["planning"] = published(target, report["sha256"])
    st.emit(report)
    return st.EXIT_OK if report["identical"] else st.EXIT_NO


def command_check(args: argparse.Namespace) -> int:
    runbook = st.absolute(args.runbook)
    target = st.absolute(args.to)
    plan = runbook / st.PLAN_FILE
    report = comparison(runbook, target, plan.read_bytes() if plan.is_file() else None)
    state = st.load_if_present(runbook)
    recorded = False
    if (
        state is not None
        and report["identical"]
        and at_exit(state["planning"])
        and lint.run(runbook)["ok"]
    ):
        with st.update(runbook) as current:
            current["planning"] = published(target, report["sha256"])
        recorded = True
    st.emit({**report, "recorded": recorded})
    return st.EXIT_OK if report["identical"] else st.EXIT_NO


def goal_line(plan: lint.Doc) -> str:
    return next(
        (line.removeprefix("Goal:").strip() for _, line in plan.top if line.startswith("Goal:")),
        "",
    )


def contract_names(plan: lint.Doc) -> list[str]:
    return [
        line[4:].strip()
        for _, line in plan.sections.get("Contracts", [])
        if line.startswith("### ")
    ]


def command_return(args: argparse.Namespace) -> int:
    runbook = st.absolute(args.runbook)
    state = st.load(runbook)
    payload: dict = {"runbook": str(runbook), "parent": state["parent"]}
    if state["parent"] is None:
        return refuse(payload, ["this run book has no parent; return hands a subplan back"])
    if not at_exit(state["planning"]):
        stage = state["planning"].get("pass", state["planning"]["stage"])
        return refuse(payload, [f"the pass is {stage}; return runs at exit"])
    checked = lint.run(runbook)
    if not checked["ok"]:
        return refuse({**payload, "lint": checked}, ["lint"])
    parent = Path(state["parent"])
    plan = lint.Doc.read(runbook / st.PLAN_FILE)
    name = state["plan_name"]
    record = {
        "goal": goal_line(plan),
        "owner": lint.subplan_owner(parent, name) or name,
        "contracts": contract_names(plan),
    }
    with st.update(parent) as parent_state:
        st.subplan_entry(parent_state, name, runbook).update({"status": "returned", **record})
    with st.update(runbook) as current:
        current["planning"] = {"stage": "handed_back", "to": str(parent), "at": st.now()}
    st.emit({**payload, **record})
    return st.EXIT_OK


def command_approve(args: argparse.Namespace) -> int:
    runbook = st.absolute(args.runbook)
    state = st.load(runbook)
    planning = state["planning"]
    who = st.worked_by(state)
    payload = {"stage": planning["stage"], "worked_by": who, "run": state["run"]}
    if planning["stage"] != "published":
        return refuse(payload, [f"the stage is {planning['stage']}; publish the plan first"])
    if st.file_sha256(runbook / st.PLAN_FILE) != planning["sha256"]:
        return refuse(payload, ["plan.md changed since it was published; publish it again"])
    if who == "undecided":
        return refuse(payload, ["no unit record exists; add each unit with runbook line add"])
    with st.update(runbook) as current:
        current["planning"] = {"stage": "approved", "sha256": planning["sha256"], "at": st.now()}
        current["run"] = {"state": "not_started", "by": who}
        payload = {"stage": "approved", "worked_by": who, "run": current["run"]}
    st.emit(payload)
    return st.EXIT_OK


def register(commands: argparse._SubParsersAction) -> None:
    for name, handler, help in (
        ("publish", command_publish, "lint plan.md, then copy it to the plan-mode file"),
        ("check", command_check, "compare plan.md with the plan-mode file"),
    ):
        parser = st.command(commands, name, help)
        st.runbook_flag(parser)
        parser.add_argument("--to", required=True, help="the plan-mode file")
        parser.set_defaults(run=handler)
    for name, handler, help in (
        ("return", command_return, "hand a subplan back to its parent run book"),
        ("approve", command_approve, "record the published plan as approved"),
    ):
        parser = st.command(commands, name, help)
        st.runbook_flag(parser)
        parser.set_defaults(run=handler)
