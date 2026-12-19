"""Tests for pass and next.

Expected values come from the design of the CLI and its state file: section 1.3
for the legal moves and their gates, section 2.2 for the commands, section 2.5 for
the route table, and the plan's Amendments (A: a wait on the pass in progress;
B: the size gate asks for repos, sessions, and subplans; the route-table change).
Gates that need real waves or lint are left to the integration tests.
"""

import json
from pathlib import Path

import pytest
from conftest import ran, set_state

PASSES = ("align", "size", "gather", "settle", "ask", "write", "verify", "exit")
# Design section 1.3: each pass's Next arms, plus align from every pass.
MOVES = {
    "align": {"size"},
    "size": {"gather"},
    "gather": {"size", "settle"},
    "settle": {"gather", "ask", "write"},
    "ask": {"align", "settle", "write"},
    "write": {"settle", "verify"},
    "verify": {"gather", "write", "exit"},
    "exit": set(),
}
LEGAL = {start: targets | {"align"} for start, targets in MOVES.items()}
GATED = {("gather", "settle"), ("write", "verify"), ("verify", "exit")}


def put_at(runbook: Path, pass_name: str) -> None:
    path = runbook / "state.json"
    state = json.loads(path.read_text())
    state["planning"]["pass"] = pass_name
    path.write_text(json.dumps(state))


def add(cli, runbook: Path, kind: str, *fields: str) -> str:
    return ran(cli, "line", "add", "--runbook", str(runbook), "--kind", kind, *fields)["id"]


def planning(runbook: Path) -> dict:
    return json.loads((runbook / "state.json").read_text())["planning"]


@pytest.mark.parametrize("start", PASSES)
def test_pass_allows_exactly_the_moves_of_the_transition_table(cli, runbook_dir, start) -> None:
    for target in PASSES:
        if target == start or (start, target) in GATED:
            continue
        put_at(runbook_dir, start)
        result = cli("pass", "--runbook", str(runbook_dir), "--to", target)
        out = json.loads(result.stdout.splitlines()[0])
        if target in LEGAL[start] and not out.get("unmet"):
            assert result.returncode == 0, (start, target, result.stdout)
            assert planning(runbook_dir)["pass"] == target
        elif target in LEGAL[start]:
            assert result.returncode == 1
        else:
            assert result.returncode == 1, (start, target)
            assert set(out["legal"]) >= LEGAL[start]
            assert planning(runbook_dir)["pass"] == start


def test_gather_to_settle_names_each_unmet_record(cli, runbook_dir) -> None:
    add(cli, runbook_dir, "assumed", "--text", "x", "--evidence", "e")
    put_at(runbook_dir, "gather")
    out = ran(cli, "pass", "--runbook", str(runbook_dir), "--to", "settle", code=1)
    assert out["refused"] is True
    assert any("assumed-1" in item for item in out["unmet"])
    assert any("unit" in item for item in out["unmet"])
    assert planning(runbook_dir)["pass"] == "gather"


def test_align_to_size_waits_on_a_confirmed_intent_and_a_story(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    intent = add(cli, runbook_dir, "intent", "--text", "do x")
    out = ran(cli, "pass", "--runbook", rb, "--to", "size", code=1)
    assert any(intent in item for item in out["unmet"])
    ran(cli, "line", "set", "--runbook", rb, intent, "--status", "confirmed", "--by", "u: yes")
    add(cli, runbook_dir, "story", "--text", "s", "--done-when", "d")
    assert ran(cli, "pass", "--runbook", rb, "--to", "size")["to"] == "size"


def test_size_to_gather_asks_for_repos_sessions_and_subplans_lines(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    put_at(runbook_dir, "size")
    out = ran(cli, "pass", "--runbook", rb, "--to", "gather", code=1)
    assert len(out["unmet"]) == 3
    for question in ("repos", "sessions", "subplans"):
        add(cli, runbook_dir, "size", "--question", question, "--answer", "a", "--fact", "f")
    ran(cli, "pass", "--runbook", rb, "--to", "gather")


def test_a_wait_on_the_pass_in_progress_is_recorded_without_a_gate(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    put_at(runbook_dir, "gather")
    add(cli, runbook_dir, "assumed", "--text", "x", "--evidence", "e")
    ran(cli, "pass", "--runbook", rb, "--to", "gather", "--waits", "delegate:reading a.py")
    assert planning(runbook_dir)["waits"] == {"on": "delegate", "note": "reading a.py"}
    ran(cli, "pass", "--runbook", rb, "--to", "gather", "--waits", "elsewhere", code=2)


def test_each_form_of_a_wait_names_what_it_waits_on(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    question = add(cli, runbook_dir, "must-determine", "--text", "a or b?")
    side = add(cli, runbook_dir, "side", "--text", "fix z")
    ran(cli, "init", "--parent", rb, "--plan-name", "kid")
    put_at(runbook_dir, "gather")
    waits = {
        "answer:user": {"on": "answer", "from": "user", "lines": [question]},
        f"mission:{side}": {"on": "mission", "line": side},
        "subplans": {"on": "subplans", "names": ["kid"]},
        "nothing": {"on": "nothing"},
    }
    for flag, held in waits.items():
        ran(cli, "pass", "--runbook", rb, "--to", "gather", "--waits", flag)
        assert planning(runbook_dir)["waits"] == held
    ran(cli, "pass", "--runbook", rb, "--to", "gather", "--waits", "mission:ghost", code=2)


def test_an_approved_plan_reopens_at_settle_only_when_asked_to(cli, runbook_dir) -> None:
    rb = str(runbook_dir)
    ran(cli, "pass", "--runbook", rb, "--to", "size", "--reopen", code=2)
    set_state(
        runbook_dir,
        planning={"stage": "approved", "sha256": "0" * 64, "at": "t"},
        run={"state": "not_started", "by": "session"},
    )
    ran(cli, "pass", "--runbook", rb, "--to", "settle", code=1)
    ran(cli, "pass", "--runbook", rb, "--to", "settle", "--reopen")
    assert planning(runbook_dir)["pass"] == "settle"
    ran(cli, "run", "start", "--runbook", rb, code=1)


def test_next_reports_the_unmet_gate_and_prints_the_pass_reference(cli, runbook_dir) -> None:
    (cli.skill / "references/writing-user-stories.md").write_text("# Stories\n\nStory text.\n")
    result = cli("next", "--runbook", str(runbook_dir))
    assert result.returncode == 1
    out = json.loads(result.stdout.splitlines()[0])
    assert out["pass"] == "align"
    assert out["unmet"]
    assert out["read"] == [{"name": "writing-user-stories", "section": None}]
    assert "Story text." in result.stdout


def test_next_routes_workers_and_lanes_once_two_units_exist(cli, runbook_dir) -> None:
    (cli.skill / "references/several-units.md").write_text("# Units\n")
    put_at(runbook_dir, "gather")
    add(cli, runbook_dir, "assumed", "--text", "x", "--evidence", "e")
    for name in ("a", "b"):
        add(cli, runbook_dir, "unit", "--name", name, "--changes", "c", "--owns", f"{name}.py")
    out = ran(cli, "next", "--runbook", str(runbook_dir), "--names-only", code=1)
    names = {entry["name"] for entry in out["read"]}
    assert {"several-units", "workers", "lanes"} <= names
