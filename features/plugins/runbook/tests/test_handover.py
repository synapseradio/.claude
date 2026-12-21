"""What one agent leaves in the run book for the next: notes, files, answers, and handoff notes."""

from pathlib import Path

from plans import COORDINATED, SESSION, size


def spawn(worker: str, agent_id: str) -> dict:
    return {
        "worker": worker,
        "agent_type": "general-purpose",
        "agent_id": agent_id,
        "model": "sonnet",
        "effort": "medium",
    }


def test_a_fresh_agent_finds_what_the_failed_one_left_on_its_unit(cli) -> None:
    runbook = cli.approved(COORDINATED)
    cli.ok("run start", runbook=runbook)
    cli.ok("worker spawn", spawn("palette-worker", "a1"), runbook=runbook)

    first = "The fallback table keeps bright black at index 8."
    second = "Legend reads that index; keep it fixed."
    table = "index\tname\thex\n8\tbright-black\t#555555\n"
    cli.ok("unit note", {"unit": "palette", "note": first}, runbook=runbook)
    cli.ok("unit note", {"unit": "palette", "note": second}, runbook=runbook)
    put = {"unit": "palette", "name": "fallback-table.tsv"}
    cli.ok("context put", put, runbook=runbook, body=table)
    failure = "failed: the fallback test reads the wrong index"
    report = {"worker": "palette-worker", "first_line": failure}
    assert cli.ok("worker report", report, runbook=runbook)["status"] == "failed"

    status = cli.ok("status", runbook=runbook)
    assert [(w["worker"], w["status"], w["reason"]) for w in status["run"]["workers"]] == [
        ("palette-worker", "failed", failure)
    ]

    assert cli.ok("worker spawn", spawn("palette-worker", "a2"), runbook=runbook)["attempt"] == 2
    unit = cli.ok("unit read", {"unit": "palette"}, runbook=runbook)
    assert [entry["note"] for entry in unit["notes"]] == [first, second]
    assert unit["context"] == ["fallback-table.tsv"]
    read = cli("context read", put, runbook=runbook)
    assert read.text == table.encode()


def test_a_researchers_answer_is_stored_for_the_unit_that_builds_on_it(cli) -> None:
    runbook = cli.approved(COORDINATED)
    cli.ok("run start", runbook=runbook)
    cli.ok("worker spawn", spawn("contrast-reader", "r1"), runbook=runbook)
    asked = {"worker": "contrast-reader"}
    assert cli.refused("answer read", asked, runbook=runbook) == (
        1,
        {"reason": "answer_missing", "worker": "contrast-reader"},
    )

    answer = "Bright black reads at 4.6 to 1 on the default background.\n"
    cli.ok("answer put", asked, runbook=runbook, body=answer)
    assert cli("answer read", asked, runbook=runbook).text == answer.encode()

    researcher = cli.ok("worker read", {"name": "contrast-reader"}, runbook=runbook)
    assert researcher["worker"]["consumed_by"] == "legend"
    stored = Path(researcher["answer"])
    assert stored == runbook / "questions/contrast-reader/answer.md"
    assert stored.read_text() == answer

    report = {"worker": "contrast-reader", "first_line": "answered: 4.6 to 1"}
    assert cli.ok("worker report", report, runbook=runbook)["status"] == "answered"
    questions = cli.ok("status", runbook=runbook)["questions"]
    assert [(q["worker"], q["answer"]) for q in questions] == [("contrast-reader", str(stored))]


def test_the_next_session_starts_from_the_handoff_note(cli) -> None:
    calls = [*SESSION]
    calls[calls.index(size("sessions", "one"))] = size("sessions", "several")
    calls.append(("plan set", {"sessions": [{"name": "first", "units": ["palette"]}]}))
    runbook = cli.approved(calls)
    asked = {"session": "first"}
    assert cli.refused("handoff read", asked, runbook=runbook) == (
        1,
        {"reason": "handoff_missing", "session": "first"},
    )

    note = {
        **asked,
        "starts_at": "the legend unit",
        "landed": [{"sha": "9d3e7aa", "subject": "Add the palette module", "base": "4be1c02"}],
        "state": "none",
        "waiting_on": "nothing",
        "learned": ["Bright black is index 8, read in src/meter/palette.ts"],
        "changed": [],
        "open": ["Does the legend need truecolor?"],
        "first_step": "bun test src/meter passes",
    }
    written = cli.ok("handoff write", note, runbook=runbook)
    rendered = Path(written["file"])
    assert rendered == runbook / "handoffs/first.md"
    assert "the legend unit" in rendered.read_text()
    assert "bun test src/meter passes" in rendered.read_text()

    assert cli.ok("handoff read", asked, runbook=runbook)["handoff"] == note
