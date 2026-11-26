"""The records of what the passes have reported, and of what a turn has blocked."""

import hashlib
import json
import os
import tempfile
from pathlib import Path

STATE_ENV = "VERIFY_MARKS_STATE_DIR"
PLUGIN_DATA_ENV = "CLAUDE_PLUGIN_DATA"
STATE_DIR_NAME = "verify-marks"
STALE_SECONDS = 24 * 60 * 60
DIR_MODE = 0o700


def fingerprint(line) -> str:
    """An identity for a line, carrying none of its text."""
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


def state_dir() -> Path:
    """The first location named: the override, the plugin's data directory, then temp.

    The harness sets PLUGIN_DATA_ENV to a directory that outlives a plugin
    update, per
    https://code.claude.com/docs/en/plugins-reference
    """
    override = os.environ.get(STATE_ENV)
    if override:
        return Path(override)
    plugin_data = os.environ.get(PLUGIN_DATA_ENV)
    if plugin_data:
        return Path(plugin_data) / STATE_DIR_NAME
    return Path(tempfile.gettempdir()) / f"epistemic-marks-{STATE_DIR_NAME}"


def state_path(directory, key) -> Path:
    safe = "".join(c for c in key if c.isalnum() or c in "-_")
    return directory / f"{safe or 'session'}.json"


def state_key(payload) -> str:
    """The identity whose reported lines this payload's record holds.

    The harness sends agent_id from within a subagent alone, per
    https://docs.claude.com/en/docs/claude-code/hooks
    """
    return payload.get("agent_id") or payload.get("session_id") or "session"


def prepare(directory) -> bool:
    """Make the directory, reporting whether it can be written."""
    try:
        directory.mkdir(parents=True, exist_ok=True, mode=DIR_MODE)
    except OSError:
        return False
    return True


def prune(directory, now) -> None:
    for path in (*directory.glob("*.json"), *directory.glob("*.jsonl")):
        try:
            if now - path.stat().st_mtime > STALE_SECONDS:
                path.unlink()
        except OSError:
            continue


def _read_json(path) -> object:
    """The value stored at `path`, or None where it is missing or unreadable."""
    try:
        return json.loads(path.read_text())
    except OSError, ValueError:
        return None


def _write_json(path, value) -> bool:
    """Store `value` at `path`, reporting whether it was written."""
    try:
        path.write_text(json.dumps(value))
    except OSError:
        return False
    return True


def unrecorded(groups, seen) -> dict[str, list[str]]:
    """The lines of each group whose fingerprint is not in `seen`, empty groups dropped."""
    fresh = {}
    for key, lines in groups.items():
        kept = [line for line in lines if fingerprint(line) not in seen]
        if kept:
            fresh[key] = kept
    return fresh


def read_reported(path) -> list:
    reported = _read_json(path)
    return reported if isinstance(reported, list) else []


def write_reported(path, reported) -> None:
    _write_json(path, reported)


def read_turn(path) -> tuple[list, int]:
    """The lines a turn has sent the model and the blocks it has drawn, as (list, int)."""
    record = _read_json(path)
    if not isinstance(record, dict):
        return [], 0
    sent, blocks = record.get("sent"), record.get("blocks")
    return (
        sent if isinstance(sent, list) else [],
        blocks if isinstance(blocks, int) and blocks > 0 else 0,
    )


def write_turn(path, sent, blocks) -> bool:
    """Store a turn's record, reporting whether it was written."""
    return _write_json(path, {"sent": sent, "blocks": blocks})


def forget_turn(path) -> None:
    """Remove a turn's record, so the turn's next pass starts it over."""
    try:
        path.unlink(missing_ok=True)
    except OSError:
        return


# sha256(url) -> {"outcome": str, "prompt_id": str | None, "status": int | None}.
# The key carries no URL text, so the file stores none.
UrlCache = dict[str, dict]


def url_cache_path(directory, session_id) -> Path:
    """Where a session's URL answers live, shared by the session's subagents."""
    return state_path(directory, f"{session_id}-urls")


def _is_cache_entry(entry) -> bool:
    return (
        isinstance(entry, dict)
        and isinstance(entry.get("outcome"), str)
        and (entry.get("prompt_id") is None or isinstance(entry.get("prompt_id"), str))
        and (entry.get("status") is None or isinstance(entry.get("status"), int))
    )


def read_url_cache(path) -> UrlCache:
    """The cache stored at `path`, without any entry of a shape another process could not have written."""
    stored = _read_json(path)
    if not isinstance(stored, dict):
        return {}
    return {key: entry for key, entry in stored.items() if _is_cache_entry(entry)}


def write_url_cache(path, cache) -> None:
    """Store the cache through a temporary file, so a concurrent reader never reads half of one.

    Where subagents write at once the last write wins, which costs a refetch.
    """
    try:
        with tempfile.NamedTemporaryFile(
            "w", dir=path.parent, prefix=f"{path.name}.", suffix=".tmp", delete=False
        ) as handle:
            json.dump(cache, handle)
        os.replace(handle.name, path)
    except OSError:
        return


def shadow_path(directory, key) -> Path:
    """Where the lines a shadowed check would have blocked are logged, one JSON object per line."""
    safe = "".join(c for c in key if c.isalnum() or c in "-_")
    return directory / f"{safe or 'session'}-shadow.jsonl"


def append_shadow(path, records) -> None:
    """Append each record as a line. A record holds fingerprints and transcript locations, never text."""
    if not records:
        return
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.writelines(json.dumps(record, sort_keys=True) + "\n" for record in records)
    except OSError:
        return
