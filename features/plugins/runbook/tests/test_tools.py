"""Tests for the `tools` command.

The expected findings are what `detect-tools.py` printed for the repository the
fixture builds, captured before the script was removed. Run with
`make test ARGS=features/plugins/runbook/tests/test_tools.py`.
"""

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from conftest import first_line


@pytest.fixture
def tool_cli(cli: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    """The cli fixture with only fake `make`, `lefthook`, and `gh` programs and git on PATH."""
    bin_dir = cli.root / "bin"
    bin_dir.mkdir()
    for name in ("make", "lefthook", "gh"):
        program = bin_dir / name
        program.write_text("#!/bin/sh\n")
        program.chmod(0o755)
    (bin_dir / "git").symlink_to(shutil.which("git") or "/usr/bin/git")
    original = type(cli).env.fget
    monkeypatch.setattr(
        type(cli),
        "env",
        property(lambda self: {**original(self), "PATH": f"{bin_dir}:/usr/bin:/bin"}),
    )
    return cli


@pytest.fixture
def repo(tool_cli) -> Path:
    path = tool_cli.repository("tools-repo")
    (path / "lefthook.yml").write_text("pre-commit: {}\n")
    (path / "Makefile").write_text("test:\n\ttrue\n")
    (path / "package.json").write_text(json.dumps({"scripts": {"test": "true"}}))
    (path / "bun.lock").write_text("")
    tool_cli.git(path, "remote", "add", "origin", "git@github.com:owner/name.git")
    return path


def test_repo_prints_the_findings_detect_tools_printed(tool_cli, repo) -> None:
    result = tool_cli("tools", "--repo", str(repo))

    assert result.returncode == 0, result.stderr
    assert first_line(result.stdout) == {
        "repository": {
            "root": str(repo.resolve()),
            "primary_checkout": str(repo.resolve()),
            "trunk": "trunk",
            "trunk_source": "the primary checkout's branch",
            "remote_host": "github.com",
        },
        "jobs": {
            "commit_hooks": [
                {"tool": "lefthook", "command": "lefthook", "evidence": ["lefthook.yml"]}
            ],
            "task_runner": [
                {"tool": "make", "command": "make", "evidence": ["Makefile"]},
                {
                    "tool": "package scripts",
                    "command": None,
                    "evidence": ["package.json", "bun.lock"],
                },
            ],
            "tracker": [
                {
                    "tool": "gh",
                    "command": "gh",
                    "evidence": ["gh on PATH", "origin is on github.com"],
                }
            ],
        },
    }


def test_configuration_without_its_command_on_path_has_a_null_command(tool_cli) -> None:
    repo = tool_cli.repository("bare")
    (repo / "justfile").write_text("test:\n  true\n")

    result = tool_cli("tools", "--repo", str(repo))

    assert first_line(result.stdout)["jobs"]["task_runner"] == [
        {"tool": "just", "command": None, "evidence": ["justfile"]}
    ]


def test_outside_a_repository_there_is_no_repository_and_no_hooks(cli, tmp_path) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "Taskfile.yml").write_text("version: 3\n")

    result = cli("tools", "--repo", str(plain))

    printed = first_line(result.stdout)
    assert printed["repository"] is None
    assert printed["jobs"]["commit_hooks"] == []
    assert [found["tool"] for found in printed["jobs"]["task_runner"]] == ["task"]


def test_runbook_records_one_tool_line_per_finding_once(tool_cli, repo, runbook_dir) -> None:
    first = tool_cli("tools", "--repo", str(repo), "--runbook", str(runbook_dir))

    assert first.returncode == 0, first.stderr
    recorded = first_line(first.stdout)["recorded"]
    assert len(recorded) == 4
    tools = [
        line
        for line in json.loads((runbook_dir / "state.json").read_text())["readiness"]
        if line["kind"] == "tool"
    ]
    assert [line["id"] for line in tools] == recorded
    assert {line["source"] for line in tools} == {"detected"}
    assert {line["job"] for line in tools} == {"commit_hooks", "task_runner", "tracker"}
    assert any("lefthook" in line["text"] for line in tools)

    again = tool_cli("tools", "--repo", str(repo), "--runbook", str(runbook_dir))

    assert first_line(again.stdout)["recorded"] == recorded
    state = json.loads((runbook_dir / "state.json").read_text())
    assert [line["id"] for line in state["readiness"] if line["kind"] == "tool"] == recorded


def test_runbook_without_state_exits_4(tool_cli, repo, tmp_path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()

    result = tool_cli("tools", "--repo", str(repo), "--runbook", str(empty))

    assert result.returncode == 4
