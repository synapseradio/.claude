"""Report the tools a plan can lean on, and record each as a tool line.

Looks at the commands on PATH and the files of the repository holding the path
given. For each job a plan has, it lists what it found, strongest first, as
{"tool", "command", "evidence"}; "command" is null where the configuration
exists and the command is missing from PATH. An empty list means the plan uses
nothing for that job. Contacts no network; prints a remote's host and never its
URL.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from runbook_cli import state as run_state
from runbook_cli.state import emit

HOOK_MANAGERS = (
    (
        "lefthook",
        (
            "lefthook.yml",
            "lefthook.yaml",
            ".lefthook.yml",
            ".lefthook.yaml",
            "lefthook.toml",
            "lefthook.json",
        ),
    ),
    ("husky", (".husky",)),
    ("pre-commit", (".pre-commit-config.yaml", ".pre-commit-config.yml")),
)
TASK_RUNNERS = (
    ("just", ("justfile", "Justfile", ".justfile")),
    ("make", ("Makefile", "makefile", "GNUmakefile")),
    ("task", ("Taskfile.yml", "Taskfile.yaml")),
    ("mise", ("mise.toml", ".mise.toml")),
)
LOCKFILES = ("bun.lock", "bun.lockb", "pnpm-lock.yaml", "yarn.lock", "package-lock.json")
TRACKERS = (
    ("gh", "github"),
    ("glab", "gitlab"),
    ("acli", None),
    ("jira", None),
    ("linear", None),
    ("ntn", None),
)


def run(args: list[str], cwd: Path) -> str | None:
    """Return a command's stdout, or None where it fails or is missing."""
    try:
        result = subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            stdin=subprocess.DEVNULL,
        )
    except OSError, subprocess.TimeoutExpired:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def finding(tool: str, command: str | None, evidence: list[str]) -> dict:
    return {"tool": tool, "command": command, "evidence": evidence}


def on_path(command: str) -> str | None:
    return command if shutil.which(command) else None


def first_present(directory: Path, names: tuple[str, ...]) -> str | None:
    present = {entry.name for entry in directory.iterdir()}
    return next((name for name in names if name in present), None)


def configured(directory: Path, table: tuple) -> list[dict]:
    """A finding for each tool of `table` whose configuration file the directory holds."""
    return [
        finding(tool, on_path(tool), [name])
        for tool, names in table
        if (name := first_present(directory, names))
    ]


def remote_host(root: Path) -> str | None:
    url = run(["git", "remote", "get-url", "origin"], root)
    if not url:
        return None
    match = re.match(r"^[a-z+]+://(?:[^@/]*@)?([^/:]+)", url) or re.match(
        r"^(?:[^@/]*@)?([^/:]+):", url
    )
    return match.group(1) if match else None


def repository(start: Path) -> dict | None:
    root = run(["git", "rev-parse", "--show-toplevel"], start)
    if not root:
        return None
    listing = run(["git", "worktree", "list", "--porcelain"], start) or ""
    primary, primary_branch = root, None
    for line in listing.splitlines():
        if line.startswith("worktree ") and primary_branch is None:
            primary = line[len("worktree ") :]
        elif line.startswith("branch refs/heads/"):
            primary_branch = line[len("branch refs/heads/") :]
            break
        elif not line:
            break
    origin_head = run(["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"], start)
    if origin_head:
        trunk, source = origin_head.split("/", 1)[1], "origin/HEAD"
    elif primary_branch:
        trunk, source = primary_branch, "the primary checkout's branch"
    else:
        trunk, source = None, None
    return {
        "root": root,
        "primary_checkout": primary,
        "trunk": trunk,
        "trunk_source": source,
        "remote_host": remote_host(Path(root)),
    }


def commit_hooks(root: Path) -> list[dict]:
    found = configured(root, HOOK_MANAGERS)
    evidence = []
    hooks_path = run(["git", "config", "--get", "core.hooksPath"], root)
    if hooks_path:
        evidence.append(f"core.hooksPath={hooks_path}")
    common = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], root)
    hooks = Path(common) / "hooks" if common else None
    if hooks and hooks.is_dir():
        evidence.extend(
            f"hooks/{hook.name}"
            for hook in sorted(hooks.iterdir())
            if hook.is_file() and not hook.name.endswith(".sample") and os.access(hook, os.X_OK)
        )
    if evidence and not found:
        found.append(finding("git hooks", None, evidence))
    return found


def task_runner(directory: Path) -> list[dict]:
    found = configured(directory, TASK_RUNNERS)
    package = directory / "package.json"
    if package.is_file():
        try:
            scripts = json.loads(package.read_text(encoding="utf-8")).get("scripts")
        except OSError, ValueError, AttributeError:
            scripts = None
        if scripts:
            lockfile = first_present(directory, LOCKFILES)
            found.append(
                finding(
                    "package scripts", None, ["package.json"] + ([lockfile] if lockfile else [])
                )
            )
    return found


def tracker(host: str | None) -> list[dict]:
    found = []
    for command, host_word in TRACKERS:
        if not on_path(command):
            continue
        evidence = [f"{command} on PATH"]
        if host and host_word and host_word in host:
            evidence.append(f"origin is on {host}")
        found.append(finding(command, command, evidence))
    return found


def detect(start: Path) -> dict:
    repo = repository(start)
    root = Path(repo["root"]) if repo else start
    return {
        "repository": repo,
        "jobs": {
            "commit_hooks": commit_hooks(root) if repo else [],
            "task_runner": task_runner(root),
            "tracker": tracker(repo["remote_host"] if repo else None),
        },
    }


def tool_text(found: dict) -> str:
    command = found["command"] or "none on PATH"
    return f"{found['tool']}; command: {command}; evidence: {', '.join(found['evidence'])}"


def record(state: dict, report: dict) -> list[str]:
    """Add a detected tool line for each finding not yet recorded; return every finding's id."""
    lines = state["readiness"]
    ids = []
    for job, findings in report["jobs"].items():
        for found in findings:
            text = tool_text(found)
            existing = next(
                (
                    line
                    for line in lines
                    if line["kind"] == "tool"
                    and line["source"] == "detected"
                    and (line["job"], line["text"]) == (job, text)
                ),
                None,
            )
            if existing is None:
                number = 1 + sum(1 for line in lines if line["kind"] == "tool")
                taken = {line["id"] for line in lines}
                while f"tool-{number}" in taken:
                    number += 1
                existing = {
                    "kind": "tool",
                    "id": f"tool-{number}",
                    "job": job,
                    "text": text,
                    "source": "detected",
                }
                lines.append(existing)
            ids.append(existing["id"])
    return ids


def command_tools(args: argparse.Namespace) -> int:
    start = run_state.absolute(args.repo)
    if not start.is_dir():
        run_state.fail(run_state.EXIT_PATH, f"{args.repo}: not a directory")
    report = detect(start)
    if args.runbook:
        with run_state.update(run_state.absolute(args.runbook)) as state:
            report["recorded"] = record(state, report)
            run_state.record_repository(state, start)
    emit(report)
    return run_state.EXIT_OK


def register(commands: argparse._SubParsersAction) -> None:
    parser = run_state.command(commands, "tools", "detect the tools a repository offers")
    parser.add_argument(
        "--repo",
        default=".",
        help="a path inside the repository to inspect (default: the current directory)",
    )
    parser.add_argument(
        "--runbook",
        help="a run book that gets one tool line for each finding of the jobs commit_hooks, task_runner, and tracker",
    )
    parser.set_defaults(run=command_tools)
