"""The call form every command follows: `command-line.md` sections 1.1 to 1.3, and checks 1, 2, and 8 of section 8."""

import fcntl
import json
from pathlib import Path

import pytest

HANDOFF = {
    "session": "first-half",
    "starts_at": "the legend unit",
    "landed": [],
    "state": "none",
    "waiting_on": "none",
    "learned": [],
    "changed": [],
    "open": [],
    "first_step": "runbook status, which reads stage approved",
}
RESEARCHER = {
    "name": "contrast-reader",
    "role": "researcher",
    "agent_type": "general-purpose",
    "model": "sonnet",
    "effort": "low",
    "work": "Finds how bright black reads on the default background.",
    "wave": 1,
}


@pytest.fixture
def filled(cli, runbook: Path) -> Path:
    """A run book holding the unit `palette`, the researcher `contrast-reader`, and one session."""
    cli.ok(
        "record add",
        {
            "kind": "unit",
            "name": "palette",
            "changes": "Move the colours.",
            "owns": ["src/meter/palette.ts"],
        },
        runbook=runbook,
    )
    cli.ok("worker set", RESEARCHER, runbook=runbook)
    cli.ok(
        "plan set", {"sessions": [{"name": "first-half", "units": ["palette"]}]}, runbook=runbook
    )
    return runbook


def data_commands(cli) -> list[tuple[str, dict, str | None]]:
    """One valid object for every data-carrying command of this lane, with its body where it takes one."""
    log_source = cli.root / "palette-tests.log"
    log_source.write_text("12 pass\n")
    return [
        ("open", {"name": "other", "directory": str(cli.root)}, None),
        ("record add", {"kind": "intent", "text": "Colours follow the terminal."}, None),
        ("record set", {"id": "palette", "changes": "Move the colour table."}, None),
        ("record drop", {"id": "palette"}, None),
        ("tools", {"path": str(cli.root)}, None),
        ("plan set", {"title": "Terminal colours for the usage meter"}, None),
        ("worker set", RESEARCHER, None),
        ("worker drop", {"name": "contrast-reader"}, None),
        ("worker read", {"name": "contrast-reader"}, None),
        ("unit read", {"unit": "palette"}, None),
        ("unit note", {"unit": "palette", "note": "Bright black stays."}, None),
        ("document put", {"name": "alignment.md"}, "The meter keeps its fallback.\n"),
        ("document read", {"name": "alignment.md"}, None),
        ("context put", {"unit": "palette", "name": "table.tsv"}, "8\tbright-black\n"),
        ("context read", {"unit": "palette", "name": "table.tsv"}, None),
        ("answer put", {"worker": "contrast-reader"}, "It reads at 4.6 to 1.\n"),
        ("answer read", {"worker": "contrast-reader"}, None),
        ("log put", {"name": "tests.log", "source": str(log_source)}, None),
        ("handoff write", HANDOFF, None),
        ("handoff read", {"session": "first-half"}, None),
    ]


def test_every_data_command_refuses_an_extra_field_and_changes_nothing(cli, filled: Path) -> None:
    for command, data, body in data_commands(cli):
        before = (filled / "state.json").read_bytes()
        result = cli(command, {**data, "colour": "red"}, runbook=filled, body=body)
        assert (result.code, result.response) == (
            2,
            {"ok": False, "reason": "field_unknown", "field": "colour"},
        ), command
        assert (filled / "state.json").read_bytes() == before, command


@pytest.mark.parametrize("command", ["status", "record list", "waves", "plan read"])
def test_a_command_without_data_reads_no_input(cli, filled: Path, command: str) -> None:
    without = cli(command, runbook=filled)
    with_text = cli(command, runbook=filled, stdin=b"not json at all")
    assert (with_text.code, with_text.response) == (without.code, without.response)


def name_fields(cli) -> list[tuple[str, dict, str, str | None]]:
    """Each command's object with one name field to replace, and the body it takes."""
    commands = data_commands(cli)
    named = {
        "record add": ({"kind": "unit", "name": "x", "changes": "c", "owns": ["a"]}, "name"),
        "worker set": (RESEARCHER, "name"),
        "worker drop": (None, "name"),
        "worker read": (None, "name"),
        "unit read": (None, "unit"),
        "unit note": (None, "unit"),
        "document put": (None, "name"),
        "document read": (None, "name"),
        "context put": (None, "unit"),
        "context read": (None, "name"),
        "answer put": (None, "worker"),
        "answer read": (None, "worker"),
        "log put": (None, "name"),
        "handoff write": (None, "session"),
        "handoff read": (None, "session"),
    }
    cases = []
    for command, data, body in commands:
        if command in named:
            replacement, field = named[command]
            cases.append((command, replacement or data, field, body))
    cases.append(("log put", {**commands[-3][1], "unit": "x"}, "unit", None))
    cases.append(("context put", {"unit": "palette", "name": "x"}, "name", "content"))
    return cases


@pytest.mark.parametrize("bad", ["..", "a/b", ".hidden"])
def test_a_name_outside_its_pattern_is_refused_and_creates_nothing(
    cli, filled: Path, bad: str
) -> None:
    for command, data, field, body in name_fields(cli):
        before = cli.tree(filled)
        result = cli(command, {**data, field: bad}, runbook=filled, body=body)
        assert (result.code, result.response) == (
            2,
            {"ok": False, "reason": "field_invalid", "field": field},
        ), command
        assert cli.tree(filled) == before, command


def test_an_unknown_command_is_refused(cli, runbook: Path) -> None:
    result = cli("record rename", runbook=runbook)
    assert (result.code, result.response) == (2, {"ok": False, "reason": "command_unknown"})
    assert result.stderr == b""


def test_a_command_without_the_run_book_names_the_argument(cli) -> None:
    result = cli("status")
    assert (result.code, result.response) == (
        2,
        {"ok": False, "reason": "argument_missing", "argument": "--runbook"},
    )


@pytest.mark.parametrize(
    ("stdin", "reason"),
    [
        (b"", "input_missing"),
        (b"  \n", "input_missing"),
        (b"{kind: intent}", "input_not_json"),
        (b'["intent"]', "input_not_object"),
        (b'{"kind": "intent", "text": "a"} {"kind": "intent"}', "input_not_object"),
    ],
)
def test_input_that_is_not_one_object_is_refused(
    cli, runbook: Path, stdin: bytes, reason: str
) -> None:
    result = cli("record add", runbook=runbook, stdin=stdin)
    assert (result.code, result.response) == (2, {"ok": False, "reason": reason})


@pytest.mark.parametrize(
    ("data", "reason", "field"),
    [
        ({"kind": "story", "text": "A reader sees colours."}, "field_missing", "done_when"),
        ({"kind": "story", "text": 7, "done_when": "a"}, "field_invalid", "text"),
        (
            {
                "kind": "unit",
                "name": "palette",
                "changes": "c",
                "owns": ["a"],
                "waits": [{"unit": "tokens"}],
            },
            "field_missing",
            "waits.0.needs",
        ),
        ({"kind": "chapter", "text": "a"}, "field_invalid", "kind"),
    ],
)
def test_a_field_defect_names_the_field_by_its_dotted_path(
    cli, runbook: Path, data: dict, reason: str, field: str
) -> None:
    result = cli("record add", data, runbook=runbook)
    assert (result.code, result.response) == (2, {"ok": False, "reason": reason, "field": field})


def test_from_reads_the_object_from_a_file_and_leaves_standard_input_unread(
    cli, runbook: Path
) -> None:
    source = cli.root / "intent.json"
    source.write_text(json.dumps({"kind": "intent", "text": "Colours follow the terminal."}))
    result = cli("record add", runbook=runbook, args=("--from", str(source)), stdin=b"garbage")
    assert result.response == {"ok": True, "id": "intent-1"}


def test_from_naming_no_file_is_refused_as_unreadable(cli, runbook: Path) -> None:
    missing = cli.root / "missing.json"
    result = cli("record add", runbook=runbook, args=("--from", str(missing)))
    assert (result.code, result.response) == (
        3,
        {"ok": False, "reason": "path_unreadable", "path": str(missing)},
    )


def test_help_prints_the_usage_line_and_the_field_names(cli) -> None:
    result = cli("unit note", args=("--help",))
    assert result.code == 0
    assert result.response["fields"] == ["unit", "note"]
    assert result.response["usage"].startswith("runbook unit note --runbook DIR")


def test_a_run_book_that_is_no_directory_is_refused(cli) -> None:
    missing = cli.root / "nowhere.runbook"
    result = cli("status", runbook=missing)
    assert (result.code, result.response) == (
        3,
        {"ok": False, "reason": "runbook_missing", "path": str(missing)},
    )


@pytest.mark.parametrize("content", [None, "{not json", json.dumps({"schema": 99})])
def test_a_directory_without_a_readable_state_is_refused(cli, content: str | None) -> None:
    directory = cli.root / "bare.runbook"
    directory.mkdir()
    if content is not None:
        (directory / "state.json").write_text(content)
    result = cli("status", runbook=directory)
    assert (result.code, result.response) == (
        3,
        {"ok": False, "reason": "state_missing", "path": str(directory / "state.json")},
    )


@pytest.mark.timeout(60)
def test_a_write_waits_for_the_lock_and_gives_up_after_ten_seconds(cli, runbook: Path) -> None:
    before = cli.state(runbook)
    with (runbook / ".state.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        result = cli("record add", {"kind": "intent", "text": "a"}, runbook=runbook)
    assert (result.code, result.response) == (3, {"ok": False, "reason": "lock_busy"})
    assert cli.state(runbook) == before


def test_a_state_file_that_cannot_be_written_is_refused(cli, runbook: Path) -> None:
    documents = runbook / "plan-documents"
    documents.chmod(0o500)
    try:
        result = cli("document put", {"name": "alignment.md"}, runbook=runbook, body="text\n")
    finally:
        documents.chmod(0o700)
    assert result.code == 3
    assert result.response["reason"] == "path_unwritable"
    assert not (documents / "alignment.md").exists()
