"""Shared pieces for the hooks that retain session content into Hindsight banks.

The server and bank naming follow the coding-agent integration: settings come from
~/.hindsight/coding-agent.json with its `harnesses.claude-code` section layered on
top, and a repo's name is the basename of its main worktree, the key
coding-agent::<repo> banks use.

Every call to the server goes through `ensure_available`, which stops the hook when
that config disables Claude Code's memory or the server misses a short /health
check, so an unreachable server costs one sub-second probe per hook run.
"""

import functools
import json
import os
import subprocess
import urllib.request
from pathlib import Path

HARNESS = "claude-code"
DAEMON_PORT = 9077
PREFLIGHT_TIMEOUT = 0.5


class HindsightUnavailable(OSError):
    """Memory is switched off for Claude Code, or the server failed its health check."""


def config() -> dict:
    path = os.environ.get("HINDSIGHT_CONFIG") or Path.home() / ".hindsight" / "coding-agent.json"
    try:
        loaded = json.loads(Path(path).read_text())
    except OSError, ValueError:
        return {}
    if not isinstance(loaded, dict):
        return {}
    return {**loaded, **((loaded.get("harnesses") or {}).get(HARNESS) or {})}


def api_url() -> str:
    """The configured apiUrl, else HINDSIGHT_API_URL, else the local daemon's port."""
    settings = config()
    url = settings.get("apiUrl") or os.environ.get("HINDSIGHT_API_URL")
    if url:
        return url.rstrip("/")
    port = settings.get("apiPort") or os.environ.get("HINDSIGHT_API_PORT") or DAEMON_PORT
    return f"http://127.0.0.1:{port}"


@functools.cache
def preflight() -> tuple[str | None, str]:
    """Returns (api url, "") when the server is usable, else (None, why not)."""
    settings = config()
    disabled = settings.get("disabled")
    if disabled is None:
        disabled = os.environ.get("HINDSIGHT_DISABLED", "").lower() in ("1", "true")
    if disabled:
        return None, f"Hindsight is disabled for {HARNESS}"
    url = api_url()
    try:
        with urllib.request.urlopen(f"{url}/health", timeout=PREFLIGHT_TIMEOUT) as response:
            response.read()
    except (OSError, ValueError) as error:
        return None, f"Hindsight at {url} failed its health check: {error}"
    return url, ""


def ensure_available() -> str:
    """Returns the API url; raises HindsightUnavailable when the server must not be called."""
    url, reason = preflight()
    if url is None:
        raise HindsightUnavailable(reason)
    return url


def repo_name(cwd) -> str | None:
    """Basename of the main worktree holding cwd, or None outside a git repository."""
    try:
        common = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True,
            text=True,
            timeout=3,
            check=True,
        ).stdout.strip()
    except OSError, subprocess.SubprocessError:
        return None
    return Path(common).parent.name or None


def retain(bank, content, document_id, tags, context) -> None:
    """Queue one document for async extraction; the server answers before extracting."""
    url = ensure_available()
    body = json.dumps(
        {
            "items": [
                {
                    "content": content,
                    "context": context,
                    "document_id": document_id,
                    "tags": tags,
                }
            ],
            "async": True,
        }
    ).encode()
    req = urllib.request.Request(
        f"{url}/v1/default/banks/{bank}/memories",
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        resp.read()
