"""The runbook CLI: one entry point for every run-book read, write, and check.

    uv run --python 3.15 --no-project runbook.py COMMAND [flags]
    uv run --python 3.15 --no-project runbook.py COMMAND --help

Each command prints one JSON object on its first stdout line. Exit codes: 0 done
or yes, 1 a verdict of no, 2 a usage error, 3 a path the command cannot read or
write, 4 a run book without a readable state.json.
Every error is one line on stderr naming the argument and the fix.
Runs on Python 3.14 and later with the standard library alone.
"""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from runbook_cli import state

MODULES = ("state", "lines", "passes", "waves", "tools", "files", "lint", "publish", "run")


def build_parser() -> state.OneLineParser:
    parser = state.OneLineParser(prog=state.PROG, allow_abbrev=False, description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name in MODULES:
        importlib.import_module(f"runbook_cli.{name}").register(commands)
    return parser


def main(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except state.StateMissing as error:
        state.fail(state.EXIT_STATE, f'{error}; run "runbook adopt --runbook DIR"')


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
