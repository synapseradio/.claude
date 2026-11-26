"""Resolving a cited path to a file that holds the cited line.

Everything here reads the local filesystem and runs no network call. A
relative path is tried under each base directory in order, then looked up by
suffix in the file listing of each repository the bases sit in.
"""

import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from .citations import PathCitation

# A file read past this size counts as holding the line.
READ_CAP = 64 * 1024 * 1024
CHUNK = 1024 * 1024
LISTING_TIMEOUT = 2.0


class PathOutcome(StrEnum):
    FOUND = "found"  # a regular file holding line `end`
    UNREADABLE = "unreadable"  # exists, permission denied: passes, like a login wall
    SHORT = "short"  # a file holding fewer lines than `end`
    NOT_A_FILE = "not_a_file"  # a directory or other non-file
    NOT_FOUND = "not_found"  # no base and no suffix lookup reached it


@dataclass(frozen=True)
class Roots:
    home: Path
    bases: tuple[Path, ...]  # existing directories, in the order tried, without repeats


def _toplevel(directory) -> Path | None:
    """The nearest ancestor of `directory`, itself included, that holds a `.git`."""
    for candidate in (directory, *directory.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def roots_from(payload, environ) -> Roots:
    """The directories a relative citation is tried from, and the home `~` stands for.

    `cwd` follows the agent into a worktree or a directory it moved to, and
    CLAUDE_PROJECT_DIR stays at the directory the session started in, per
    https://code.claude.com/docs/en/hooks
    """
    named = [payload.get("cwd"), environ.get("CLAUDE_PROJECT_DIR")]
    bases: list[Path] = []
    for value in named:
        if not isinstance(value, str) or not value:
            continue
        directory = Path(value)
        top = _toplevel(directory)
        for candidate in (directory, top):
            if candidate is not None and candidate.is_dir() and candidate not in bases:
                bases.append(candidate)
    return Roots(Path(environ.get("HOME") or Path.home()), tuple(bases))


def git_listing(toplevel) -> list[str]:
    """Every file git lists under `toplevel`, tracked or not and ignored files left out; empty where git cannot say."""
    try:
        completed = subprocess.run(
            [
                "git",
                "-C",
                str(toplevel),
                "ls-files",
                "--cached",
                "--others",
                "--exclude-standard",
                "-z",
            ],
            capture_output=True,
            check=False,
            timeout=LISTING_TIMEOUT,
        )
    except OSError, subprocess.SubprocessError:
        return []
    if completed.returncode != 0:
        return []
    return [name for name in completed.stdout.decode("utf-8", errors="replace").split("\0") if name]


def _lines_held(path, wanted) -> int:
    """The lines the file holds, counting a last line with no newline.

    The count stops growing once it reaches `wanted` or the file has been
    read to READ_CAP, and either way is at least `wanted` then.
    """
    count, read, last = 0, 0, b"\n"
    with open(path, "rb") as handle:
        while chunk := handle.read(CHUNK):
            count += chunk.count(b"\n")
            last = chunk[-1:]
            read += len(chunk)
            if count >= wanted or read >= READ_CAP:
                return max(count, wanted)
    return count + (last != b"\n")


def _judge(path, wanted) -> tuple[PathOutcome, str]:
    """Whether `path` is a file holding line `wanted`."""
    try:
        if not path.is_file():
            return (PathOutcome.NOT_A_FILE, "") if path.exists() else (PathOutcome.NOT_FOUND, "")
        held = _lines_held(path, wanted)
    except PermissionError:
        return PathOutcome.UNREADABLE, ""
    except OSError:
        return PathOutcome.NOT_FOUND, ""
    if held >= wanted:
        return PathOutcome.FOUND, ""
    return PathOutcome.SHORT, f"holds {held} {'line' if held == 1 else 'lines'}"


def _expand(path, home) -> Path:
    if path.startswith("$HOME/"):
        path = "~/" + path[len("$HOME/") :]
    if path == "~" or path.startswith("~/"):
        return home / path[2:]
    return Path(os.path.expanduser(path))


def _suffix_hits(path, listings) -> list[Path]:
    """The listed files that are `path` or end in `/path`, under the repository each listing came from."""
    wanted = path.removeprefix("./")
    return [
        top / name
        for top, names in listings.items()
        for name in names
        if name == wanted or name.endswith(f"/{wanted}")
    ]


def check_paths(
    cites: list[PathCitation],
    roots: Roots,
    *,
    list_files: Callable[[Path], list[str]] = git_listing,
) -> dict[PathCitation, tuple[PathOutcome, str]]:
    """What each cited path resolves to, with the line count where it is short.

    A path not found under a base is looked up by suffix in each distinct
    repository holding a base. The listing of a repository is read at most
    once per call, and only where some path needs it.
    """
    listings: dict[Path, list[str]] | None = None
    results = {}
    for cite in cites:
        expanded = _expand(cite.path, roots.home)
        if expanded.is_absolute():
            results[cite] = _judge(expanded, cite.end)
            continue
        outcomes = [_judge(base / expanded, cite.end) for base in roots.bases]
        reached = [outcome for outcome in outcomes if outcome[0] is not PathOutcome.NOT_FOUND]
        verdict = next(
            (o for o in reached if o[0] in {PathOutcome.FOUND, PathOutcome.UNREADABLE}),
            reached[0] if reached else None,
        )
        if verdict is None:
            if listings is None:
                tops = {top for base in roots.bases if (top := _toplevel(base)) is not None}
                listings = {top: list_files(top) for top in sorted(tops)}
            hits = [_judge(hit, cite.end) for hit in _suffix_hits(cite.path, listings)]
            found = [hit for hit in hits if hit[0] is PathOutcome.FOUND]
            verdict = (found or hits or [(PathOutcome.NOT_FOUND, _tried_from(roots))])[0]
        results[cite] = verdict
    return results


def _tried_from(roots) -> str:
    return f"from {roots.bases[0]}" if roots.bases else "with no working directory known"
