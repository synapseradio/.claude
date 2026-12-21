"""What every `runbook` call promises its caller, whatever the command."""

import fcntl
import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import Cli, contents
from plans import COORDINATED, STORY, TO_EXIT

CLOCK = Path(__file__).parent / "support/run_with_moving_clock.py"
LOCK_SECONDS = 10


@pytest.mark.parametrize(
    ("command", "stdin", "book", "code", "reason"),
    [
        ("approve", None, "opened", 1, "not_published"),
        ("record add", b"not json", "opened", 2, "input_not_json"),
        ("status", None, "empty", 3, "state_missing"),
    ],
)
def test_a_refusal_names_its_reason_and_exit_code_and_changes_nothing(
    cli: Cli, command: str, stdin: bytes | None, book: str, code: int, reason: str
) -> None:
    runbook = cli.open() if book == "opened" else cli.root / "empty"
    runbook.mkdir(exist_ok=True)

    refused, response = cli.refused(command, runbook=runbook, stdin=stdin)
    assert (refused, response["reason"]) == (code, reason)


def test_data_comes_from_a_file_or_standard_input_and_a_command_without_data_ignores_it(
    cli: Cli,
) -> None:
    runbook = cli.open()
    cli.ok("record add", {"kind": "intent", "text": "Typed in."}, runbook=runbook)
    given = cli.root / "given.json"
    given.write_text(json.dumps({"kind": "intent", "text": "Read from a file."}))
    cli.ok("record add", runbook=runbook, args=("--from", str(given)), stdin=b"not json")

    listed = cli("record list", runbook=runbook).stdout
    assert b"Typed in." in listed
    assert b"Read from a file." in listed

    helped = cli("record add", args=("--help",))
    assert helped.code == 0
    assert helped.response["ok"] is True
    assert all(word in helped.stdout for word in (b"record add", b'"kind"', b'"text"'))

    command = [sys.executable, "-I", str(cli.script), "status", "--runbook", str(runbook)]
    with subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=cli.env,
        cwd=cli.root,
    ) as process:
        try:
            assert process.wait(timeout=30) == 0, "status waited for its standard input"
        finally:
            process.kill()
            process.wait()


def test_a_name_that_could_leave_the_run_book_is_refused_and_creates_nothing(cli: Cli) -> None:
    runbook = cli.open()
    before = contents(cli.root)

    refused = cli.refused("document put", {"name": "../x"}, runbook=runbook, body="text")
    assert refused == (2, {"reason": "field_invalid", "field": "name"})

    opened = cli(
        "open",
        {
            "name": "../x",
            "directory": str(cli.repo),
            "home_template": "{data}/{plan}.runbook",
            "plugin_data": str(cli.data),
        },
    )
    assert (opened.code, opened.response["reason"]) == (2, "field_invalid")
    assert contents(cli.root) == before


def test_a_write_to_a_busy_run_book_waits_ten_seconds_then_is_refused(cli: Cli) -> None:
    runbook = cli.open()
    slept = cli.root / "slept"
    before = contents(runbook)

    with (runbook / ".state.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            result = cli.python(
                str(CLOCK),
                str(slept),
                str(cli.script),
                "record",
                "add",
                "--runbook",
                str(runbook),
                stdin=json.dumps(STORY).encode(),
            )
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)

    assert result.stderr == b""
    assert result.returncode == 3
    assert json.loads(result.stdout.split(b"\n", 1)[0]) == {"ok": False, "reason": "lock_busy"}
    assert float(slept.read_text()) >= LOCK_SECONDS, "the call gave up before ten seconds"
    assert contents(runbook) == before


def test_each_stage_accepts_only_the_writes_the_design_gives_it(cli: Cli) -> None:
    runbook = cli.plan(COORDINATED)
    note = {"unit": "palette", "note": "Bright black stays at index 8."}
    plan_mode_file = {"plan_mode_file": str(cli.home / "quiet-otter.md")}

    cli.ok("wait set", {"on": "delegate", "note": "a reader of the contrast"}, runbook=runbook)
    refused = cli.refused("pass move", {"to": "exit"}, runbook=runbook)
    assert refused[0] == 1, "a move the table lacks is refused with exit 1"
    cli.ok("wait clear", runbook=runbook)
    for command, data in TO_EXIT:
        cli.ok(command, data, runbook=runbook)

    cli.ok("publish", plan_mode_file, runbook=runbook)
    cli.ok("document put", {"name": "alignment.md"}, runbook=runbook, body="The palette.")
    assert cli.refused("wait set", {"on": "delegate", "note": "x"}, runbook=runbook) == (
        1,
        {"reason": "not_planning", "stage": "published"},
    )

    cli.ok("approve", runbook=runbook)
    cli.ok("unit note", note, runbook=runbook)
    assert cli.refused("record add", STORY, runbook=runbook) == (
        1,
        {"reason": "stage_closed", "stage": "approved"},
    )

    cli.ok("run start", runbook=runbook)
    cli.ok("unit note", note, runbook=runbook)
    code, response = cli.refused("reopen", runbook=runbook)
    assert (code, response["reason"]) == (1, "run_live")
