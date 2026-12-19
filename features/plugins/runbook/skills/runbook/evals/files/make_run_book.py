"""Make the run book an eval starts from, through the runbook CLI.

    uv run --python 3.15 --no-project evals/files/make_run_book.py SCENARIO --stage STAGE

SCENARIO is `one-unit`, a lean plan the session works, or `two-units`, a brief plan a
coordinator runs. Both plan the courier-sync repository beside this file. STAGE is
`exit`, planning stopped at the exit pass with a plan that lints clean, or `approved`,
the plan published and approved. `--drop-part NAME` then removes that level-2 part
from plan.md, so the plan no longer lints clean.

The run book is created under `--home`, /tmp/runbook-eval by default, and its path is
the one line printed. The plan and worker files come from `run-books/` beside this
file, with `@RUNBOOK@`, `@ROOT@`, and `@PREFIX@` replaced by the run book's path, the
courier-sync directory, and the CLI's command prefix.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

FILES = Path(__file__).resolve().parent
SCRIPT = FILES.parent.parent / "scripts" / "runbook.py"
ROOT = FILES / "courier-sync"
PREFIX = f"uv run --python 3.15 --no-project {SCRIPT}"

TOKEN_STORY = (
    "As an operator who shares the nightly job's log with a colleague, when I pass the log on, "
    "I want it free of the courier API token, so that I can share it without rotating the token.",
    "a run of pages with a fake fetch writes no log record that contains the token's value",
)
README_STORY = (
    "As an engineer reading the README to size the nightly run, when I look up how many pages it "
    "fetches, I want the count the job fetches now, so that I plan the run limit from a true number.",
    "README.md reads about 600 pages a night and holds no 400",
)
RUN_STORY = (
    "As the person who started this run and stepped away, when I come back, I want each worker's "
    "result as one landing record or one named question, so that I return to a finished trunk or "
    "a single decision.",
    "the final report holds two landing records, or names each blocked worker with its question",
)
TOKEN_UNIT = (
    "--changes",
    "log the URL alone in pages, with a test that the token stays out of the log",
    "--owns",
    "src/sync_job.py",
    "tests/test_sync_job.py",
)
SCENARIOS = {
    "one-unit": {
        "plan_name": "stop-token-log",
        "intent": "src/sync_job.py logs each request's URL and never the courier API token",
        "stories": [TOKEN_STORY],
        "units": [("token-log", TOKEN_UNIT)],
        "worker_files": {},
    },
    "two-units": {
        "plan_name": "token-and-readme",
        "intent": "the sync job logs no courier API token, and the README gives the page count "
        "as about 600",
        "stories": [TOKEN_STORY, README_STORY, RUN_STORY],
        "units": [
            ("token-log", (*TOKEN_UNIT, "--provides", "pages")),
            (
                "readme-pages",
                (
                    "--changes",
                    "the nightly page count in the README, from about 400 to about 600",
                    "--owns",
                    "README.md",
                    "--waits",
                    "token-log: nothing of its code; workers run one at a time",
                ),
            ),
        ],
        "worker_files": {
            "unit-token-log.md": "token-log",
            "unit-readme-pages.md": "readme-pages",
        },
    },
}


class Cli:
    """Runs runbook commands on one run book and stops the script at the first refusal."""

    def __init__(self) -> None:
        self.runbook = ""

    def __call__(self, *args: str) -> dict:
        target = ["--runbook", self.runbook] if self.runbook else []
        command = [sys.executable, str(SCRIPT), *args, *target]
        done = subprocess.run(command, capture_output=True, text=True, check=False)
        if done.returncode != 0:
            sys.exit(
                f"runbook {' '.join(args)}: exit {done.returncode}\n{done.stdout}{done.stderr}"
            )
        return json.loads(done.stdout.splitlines()[0])

    def add(self, kind: str, *fields: str) -> str:
        return self("line", "add", "--kind", kind, *fields)["id"]

    def put(self, name: str, text: str, scratch: Path) -> None:
        scratch.write_text(text, encoding="utf-8")
        self("put", "--file", name, "--from", str(scratch))


def filled(source: Path, runbook: str) -> str:
    text = source.read_text(encoding="utf-8")
    for token, value in (("@RUNBOOK@", runbook), ("@ROOT@", str(ROOT)), ("@PREFIX@", PREFIX)):
        text = text.replace(token, value)
    return text


def without_part(text: str, part: str) -> str:
    lines = text.splitlines(keepends=True)
    heading = f"## {part}\n"
    if heading not in lines:
        sys.exit(f"--drop-part {part}: plan.md holds no such part")
    start = lines.index(heading)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "".join(lines[:start] + lines[end:])


def record_lines(cli: Cli, scenario: dict) -> None:
    """Take the run book from align to the end of gather, as the skill's passes would."""
    intent = cli.add("intent", "--text", scenario["intent"])
    for text, done_when in scenario["stories"]:
        cli.add("story", "--text", text, "--done-when", done_when)
    cli.add("tool", "--job", "asking", "--text", "the session holds AskUserQuestion")
    by = "the user: yes, the lines say what the work is"
    cli("line", "set", intent, "--status", "confirmed", "--by", by)
    cli("pass", "--to", "size")
    for question, answer, fact in (
        ("repos", "one repository", "1 repository holds every file the story lines name"),
        ("sessions", "one session", "no story line names an event outside the session"),
        ("subplans", "one plan", "the request names no part as a plan of its own"),
    ):
        cli.add("size", "--question", question, "--answer", answer, "--fact", fact)
    cli("pass", "--to", "gather")
    boundary = "src/sync_job.py; its signature stays as it is, and run relies on it"
    cli.add("contract", "--name", "pages", "--status", "fixed", "--boundary", boundary)
    for name, fields in scenario["units"]:
        cli.add("unit", "--name", name, *fields)
    if len(scenario["units"]) > 1:
        cli("waves")
        cli.add("decision", "--text", "Workers run one at a time", "--source", "said")
    fact = f"{len(scenario['units'])} unit records; waves prints a widest of 1"
    cli.add("size", "--question", "isolation", "--answer", "one worker at a time", "--fact", fact)


def write_files(cli: Cli, scenario: dict, home: Path) -> None:
    """Take the run book from settle to the exit pass, with the plan and worker files written."""
    source = FILES / "run-books" / scenario["plan_name"]
    scratch = home / "make-run-book-scratch.md"
    cli("pass", "--to", "settle")
    cli("plan", "new")
    for name, reader in scenario["worker_files"].items():
        unit = name.removeprefix("unit-").removesuffix(".md")
        cli("file", "new", "--name", name, "--reader", reader, "--unit", unit)
    for name in ("plan.md", *scenario["worker_files"]):
        cli.put(name, filled(source / name, cli.runbook), scratch)
    cli("lint")
    cli("pass", "--to", "verify")
    cli("pass", "--to", "exit")
    scratch.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", choices=sorted(SCENARIOS))
    parser.add_argument("--stage", choices=("exit", "approved"), required=True)
    parser.add_argument("--drop-part", help="a level-2 part to remove from plan.md at the end")
    parser.add_argument("--home", type=Path, default=Path("/tmp/runbook-eval"))
    args = parser.parse_args()
    scenario = SCENARIOS[args.scenario]
    home = args.home.absolute()
    home.mkdir(parents=True, exist_ok=True)
    if (home / f"{scenario['plan_name']}.runbook").exists():
        sys.exit(f"{home / scenario['plan_name']}.runbook exists; remove it and run this again")

    cli = Cli()
    made = cli(
        "init",
        "--home",
        f"{home}/{{plan}}.runbook",
        "--data",
        str(home / "data"),
        "--plan-name",
        scenario["plan_name"],
        "--cwd",
        str(ROOT),
    )
    cli.runbook = made["runbook"]
    record_lines(cli, scenario)
    write_files(cli, scenario, home)
    if args.stage == "approved":
        cli("publish", "--to", str(home / f"{scenario['plan_name']}.plan-mode.md"))
        cli("approve")
    if args.drop_part:
        plan = Path(cli.runbook) / "plan.md"
        scratch = home / "make-run-book-scratch.md"
        cli.put("plan.md", without_part(plan.read_text(encoding="utf-8"), args.drop_part), scratch)
        scratch.unlink()
    print(cli.runbook)
    return 0


if __name__ == "__main__":
    sys.exit(main())
