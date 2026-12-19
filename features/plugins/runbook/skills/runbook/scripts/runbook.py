"""The runbook script: one command per call, one JSON object in, one JSON object out.

    uv run --python 3.15 --no-project runbook.py COMMAND [--runbook DIR] [--from FILE]
    uv run --python 3.15 --no-project runbook.py COMMAND --help

`features/plugins/runbook/docs/design/command-line.md` states every command,
field, response, and reason. Runs on Python 3.14 and later with the standard
library alone.
"""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from runbook_cli import call

MODULES = ("files", "records", "tools", "waves")
LATER_MODULES = ("passes", "validate", "publish", "run")


def commands() -> dict[str, call.Command]:
    """Every command of the modules that define `COMMANDS`, keyed by its words."""
    found: list[call.Command] = []
    for name in MODULES:
        found += importlib.import_module(f"runbook_cli.{name}").COMMANDS
    for name in LATER_MODULES:
        try:
            module = importlib.import_module(f"runbook_cli.{name}")
        except ImportError:
            continue
        found += getattr(module, "COMMANDS", [])
    return call.table(found)


if __name__ == "__main__":
    sys.exit(call.main(sys.argv[1:], commands()))
