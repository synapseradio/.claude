"""Make the run book an eval starts from, through the runbook CLI.

    uv run --python 3.15 --no-project evals/files/make_run_book.py SCENARIO --stage STAGE

SCENARIO is `one-unit`, a lean plan the session works, or `two-units`, a brief plan a
coordinator runs. Both plan the courier-sync repository beside this file. STAGE is
`exit`, planning stopped at the exit pass with a plan that validates, or `approved`,
the plan published and approved. `--unchecked-story` then adds a story record with
no `check`, so `validate` and `publish` report the story's check as missing.

The run book is created under `--home`, /tmp/runbook-eval by default, and its path is
the one line printed. Each scenario's calls come from `run-books/[plan].json` beside
this file: the plan's name, then each call as a command and its JSON object, in order,
with `@ROOT@` replaced by the courier-sync directory. `--unchecked-story` goes with
`--stage exit` alone, since an approved run book refuses a new record.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

FILES = Path(__file__).resolve().parent
SCRIPT = FILES.parent.parent / "scripts" / "runbook.py"
ROOT = FILES / "courier-sync"
SCENARIOS = {"one-unit": "stop-token-log", "two-units": "token-and-readme"}
UNCHECKED_STORY = {
    "kind": "story",
    "text": "As an operator who reads the nightly job's log, when a request fails, I want its URL in "
    "the log, so that I can find the failing page without the token.",
    "done_when": "a failed request's log record names its URL",
}


class Cli:
    """Runs runbook commands on one run book and stops the script at the first refusal."""

    def __init__(self) -> None:
        self.runbook = ""

    def __call__(self, command: str, data: dict | None = None) -> dict:
        target = ["--runbook", self.runbook] if self.runbook else []
        stdin = json.dumps(data) if data is not None else None
        done = subprocess.run(
            [sys.executable, str(SCRIPT), *command.split(), *target],
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode != 0:
            sys.exit(f"runbook {command}: exit {done.returncode}\n{done.stdout}{done.stderr}")
        return json.loads(done.stdout.splitlines()[0])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", choices=sorted(SCENARIOS))
    parser.add_argument("--stage", choices=("exit", "approved"), required=True)
    parser.add_argument("--unchecked-story", action="store_true", help=UNCHECKED_STORY["text"])
    parser.add_argument("--home", type=Path, default=Path("/tmp/runbook-eval"))
    args = parser.parse_args()
    name = SCENARIOS[args.scenario]
    text = (FILES / "run-books" / f"{name}.json").read_text(encoding="utf-8")
    scenario = json.loads(text.replace("@ROOT@", str(ROOT)))
    home = args.home.absolute()
    home.mkdir(parents=True, exist_ok=True)
    if (home / f"{name}.runbook").exists():
        sys.exit(f"{home / name}.runbook exists; remove it and run this again")

    cli = Cli()
    made = cli(
        "open",
        {
            "name": name,
            "directory": str(ROOT),
            "home_template": f"{home}/{{plan}}.runbook",
            "plugin_data": str(home / "data"),
        },
    )
    cli.runbook = made["runbook"]
    for command, data in scenario["calls"]:
        cli(command, data)
    if args.stage == "approved":
        cli("publish", {"plan_mode_file": str(home / f"{name}.plan-mode.md")})
        cli("approve")
    if args.unchecked_story:
        cli("record add", UNCHECKED_STORY)
    print(cli.runbook)
    return 0


if __name__ == "__main__":
    sys.exit(main())
