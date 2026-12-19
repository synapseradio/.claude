"""The plan lint: a run book's plan and worker files checked against their templates.

`run` applies the eleven checks of design section 2.2 and returns one problem per
finding, each naming its run book, file, line, and check. A run book without
`state.json` gets the checks that read only its files, and the report names the
checks it skipped.
"""

import argparse
import functools
import re
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

from runbook_cli import state as st
from runbook_cli import waves

PLAN_ASSETS = ("plan-{form}.md", "lane-block.md", "repo-block.md", "handoff-note.md")
FILE_ASSETS = ("run-book-file.md", "lane-block.md")
BLOCK_OPEN = re.compile(r"^(`{3,})markdown\s*$")
FENCE = re.compile(r"^(`{3,})")
BRACKET = re.compile(r"\[[^\[\]\n]+\]")
WAVE_HEADING = re.compile(r"^### (?:Lane )?(.+?) \(wave (\d+)\)\s*$")
ONE_AT_A_TIME = "one worker at a time"

LEAN_PARTS = ("Glossary", "Target outcomes", "Boundaries", "Work", "Constraints", "Verification")
BRIEF_PARTS = (
    "Glossary",
    "Target outcomes",
    "Perspective",
    "Task",
    "Contracts",
    "Work",
    "Tooling",
    "Constraints",
    "Invitations",
    "Verification",
)
NEEDS_STATE = {
    4: "the Run line's arm is read against worked_by from unit records",
    5: "the story count is read from story records",
    10: "waves are computed from unit records",
    11: "ownership is read from unit records and worker-file records",
}


@dataclass
class Doc:
    """A Markdown file as numbered lines, with its level-2 sections outside fences."""

    name: str
    lines: list[str]
    sections: dict[str, list[tuple[int, str]]] = field(default_factory=dict)
    top: list[tuple[int, str]] = field(default_factory=list)
    headings: list[tuple[int, str]] = field(default_factory=list)

    @classmethod
    def read(cls, path: Path) -> Doc:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            st.fail(st.EXIT_PATH, f"{path}: cannot read ({error.strerror}); check --runbook")
        doc = cls(path.name, text.splitlines())
        current = doc.top
        fence = ""
        for number, line in enumerate(doc.lines, start=1):
            opened = FENCE.match(line)
            if fence:
                if opened and line.strip() == fence:
                    fence = ""
                current.append((number, line))
                continue
            if opened:
                fence = opened.group(1)
            elif line.startswith("#"):
                doc.headings.append((number, line))
                if line.startswith("## "):
                    current = doc.sections.setdefault(line[3:].strip(), [])
                    continue
            current.append((number, line))
        return doc

    def heading_line(self, title: str) -> int | None:
        return next((n for n, line in self.headings if line == f"## {title}"), None)

    def bullets(self, section: str) -> list[tuple[int, str]]:
        return [(n, line) for n, line in self.sections.get(section, []) if line.startswith("- ")]

    def first(self, needle: str) -> int:
        return next(n for n, line in enumerate(self.lines, start=1) if needle in line)


class Report:
    def __init__(self, runbook: Path) -> None:
        self.runbook = runbook
        self.problems: list[dict] = []

    def add(self, check: int, file: str, line: int | None, message: str) -> None:
        self.problems.append(
            {
                "runbook": str(self.runbook),
                "file": file,
                "line": line,
                "check": check,
                "message": message,
            }
        )


@functools.cache
def template_blocks(name: str) -> list[tuple[str, str]]:
    """Return (heading, text) for each fenced markdown block of an asset."""
    path = st.ASSETS / name
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as error:
        st.fail(st.EXIT_PATH, f"{path}: cannot read ({error.strerror}); restore the assets file")
    blocks = []
    heading = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        opened = BLOCK_OPEN.match(line.rstrip())
        if line.startswith("## "):
            heading = line[3:].strip()
        if opened:
            end = next(
                (i for i in range(index + 1, len(lines)) if lines[i].rstrip() == opened.group(1)),
                None,
            )
            if end is None:
                st.fail(st.EXIT_PATH, f"{path}: a block opened at line {index + 1} never closes")
            blocks.append((heading, "\n".join(lines[index + 1 : end])))
            index = end
        index += 1
    if not blocks:
        st.fail(st.EXIT_PATH, f"{path}: no fenced markdown block; restore the assets file")
    return blocks


@functools.cache
def placeholders(assets: tuple[str, ...]) -> list[str]:
    found: dict[str, None] = {}
    for name in assets:
        for _, text in template_blocks(name):
            found.update(dict.fromkeys(BRACKET.findall(text)))
    return list(found)


def written(path: Path) -> tuple[str, ...]:
    """The forms a plan may write a path in: absolute, and with a leading ~ under home."""
    home = Path.home()
    if path.is_relative_to(home):
        return (str(path), "~/" + str(path.relative_to(home)))
    return (str(path),)


def mentions(text: str, path: Path) -> bool:
    return any(form in text for form in written(path))


def run(runbook: Path, recurse: bool = True) -> dict:
    report = Report(runbook)
    state = st.load_if_present(runbook)
    if state is None:
        who = st.legacy_worked_by(runbook)
        has_subplans = bool(st.subplan_dirs(runbook))
    else:
        who = st.worked_by(state)
        has_subplans = bool(state["subplans"])
    form = st.plan_form(who, has_subplans)
    skipped = (
        [{"check": n, "reason": f"no state.json: {why}"} for n, why in NEEDS_STATE.items()]
        if state is None
        else []
    )
    plan_path = runbook / st.PLAN_FILE
    if not plan_path.is_file():
        report.add(1, st.PLAN_FILE, None, "plan.md is missing; write it with runbook plan new")
        return {"ok": False, "form": form, "problems": report.problems, "skipped": skipped}
    plan = Doc.read(plan_path)
    units = st.of(state, "unit") if state else []

    check_parts(report, plan, form, who, has_subplans, len(units))
    check_placeholders(report, plan, placeholders(tuple(a.format(form=form) for a in PLAN_ASSETS)))
    check_glossary(report, plan, runbook)
    if state is not None:
        check_run_arm(report, plan, state, who)
    check_stories(report, plan, state)
    if form == "brief":
        check_tooling(report, plan)
    check_workers(report, plan, runbook, state, who)
    check_subplans(report, plan, runbook, state, recurse)
    if state is not None and len(units) >= 2:
        placed = check_waves(report, plan, state, units)
        check_ownership(report, state, units, placed)
    return {
        "ok": not report.problems,
        "form": form,
        "problems": report.problems,
        "skipped": skipped,
    }


def check_parts(
    report: Report, plan: Doc, form: str, who: str, has_subplans: bool, unit_count: int
) -> None:
    starts = ("Goal:", "Run:", "Shape:") if form == "brief" else ("Goal:", "Run:")
    for start in starts:
        if not any(line.startswith(start) for _, line in plan.top):
            report.add(1, plan.name, None, f"the {start[:-1]} line is missing")
    parts = list(LEAN_PARTS if form == "lean" else BRIEF_PARTS)
    if form == "brief":
        if who == "coordinator":
            parts.append("Coordination")
        if has_subplans:
            parts.append("Subplans")
        if unit_count >= 3:
            parts.append("Module map")
    for part in parts:
        if part not in plan.sections:
            report.add(1, plan.name, None, f"the {form} form requires ## {part}; it is missing")


def check_placeholders(report: Report, doc: Doc, brackets: list[str]) -> None:
    text = "\n".join(doc.lines)
    for bracket in brackets:
        if bracket in text:
            report.add(2, doc.name, doc.first(bracket), f"template placeholder left: {bracket}")


def check_glossary(report: Report, plan: Doc, runbook: Path) -> None:
    lines = [(n, line) for n, line in plan.bullets("Glossary") if line.startswith("- run book:")]
    if not lines:
        line = plan.heading_line("Glossary")
        report.add(3, plan.name, line, "the Glossary has no '- run book:' line")
    elif not any(mentions(line, runbook) for _, line in lines):
        report.add(3, plan.name, lines[0][0], f"the run book line does not name {runbook}")


def arm_pattern(heading: str) -> re.Pattern[str]:
    text = next(text for name, text in template_blocks("plan-brief.md") if name == heading)
    pieces = BRACKET.split(text.strip())
    return re.compile(".+?".join(re.escape(piece) for piece in pieces))


def check_run_arm(report: Report, plan: Doc, state: dict, who: str) -> None:
    if who == "undecided":
        report.add(
            4, plan.name, None,
            "worked_by is undecided: no unit record exists; add each unit with "
            "runbook line add --kind unit",
        )  # fmt: skip
        return
    run_lines = [(n, line) for n, line in plan.top if line.startswith("Run:")]
    if not run_lines:
        return
    heading = st.RUN_ARMS[(state["parent"] is not None, who)]
    number, line = run_lines[0]
    if not arm_pattern(heading).fullmatch(line.strip()):
        report.add(
            4, plan.name, number, f"the Run line is not the arm '{heading}' (worked_by {who})"
        )


def check_stories(report: Report, plan: Doc, state: dict | None) -> None:
    rows = plan.sections.get("Target outcomes", [])
    stories = [(i, n) for i, (n, line) in enumerate(rows) if line.startswith("- ")]
    done_when = 0
    for position, (index, number) in enumerate(stories):
        stop = stories[position + 1][0] if position + 1 < len(stories) else len(rows)
        if any(line.strip().startswith("- Done when") for _, line in rows[index + 1 : stop]):
            done_when += 1
        else:
            report.add(5, plan.name, number, "this story has no 'Done when' line")
    if state is not None:
        records = len(st.of(state, "story"))
        if records != len(stories):
            line = plan.heading_line("Target outcomes")
            report.add(
                5, plan.name, line,
                f"Target outcomes holds {len(stories)} stories; state holds {records} story records",
            )  # fmt: skip
    checks = plan.bullets("Verification")
    if len(checks) < done_when:
        report.add(
            6, plan.name, plan.heading_line("Verification"),
            f"Verification holds {len(checks)} bullets for {done_when} Done-when lines",
        )  # fmt: skip


def check_tooling(report: Report, plan: Doc) -> None:
    for number, line in plan.bullets("Tooling"):
        if not st.DATE.search(line):
            report.add(7, plan.name, number, "this Tooling bullet carries no YYYY-MM-DD date")


def roster_rows(plan: Doc) -> list[tuple[int, dict[str, str]]]:
    rows: list[tuple[int, str]] = []
    in_roster = False
    for number, line in plan.sections.get("Coordination", []):
        if line.startswith("#"):
            in_roster = line.strip() == "### Roster"
        elif in_roster and line.startswith("|"):
            rows.append((number, line))
    if len(rows) < 2:
        return []
    header = [cell.strip() for cell in rows[0][1].strip("|").split("|")]
    return [
        (n, dict(zip(header, (cell.strip() for cell in line.strip("|").split("|")), strict=False)))
        for n, line in rows[2:]
    ]


def subplan_owner(runbook: Path, name: str) -> str | None:
    """The agent of the Roster row that owns the subplan `name`, where the plan has one."""
    if not (runbook / st.PLAN_FILE).is_file():
        return None
    rows = roster_rows(Doc.read(runbook / st.PLAN_FILE))
    return next(
        (row.get("agent") for _, row in rows if row.get("owns", "") == f"subplan {name}"), None
    )


def check_workers(report: Report, plan: Doc, runbook: Path, state: dict | None, who: str) -> None:
    text = "\n".join(plan.lines)
    brackets = placeholders(FILE_ASSETS)
    for path in st.worker_files(runbook):
        if not mentions(text, path):
            report.add(8, plan.name, None, f"plan.md does not name the worker file {path}")
        doc = Doc.read(path)
        if not doc.headings or doc.headings[-1][1].strip() != "## Notes":
            report.add(8, doc.name, len(doc.lines) or None, "the file does not end with ## Notes")
        check_placeholders(report, doc, brackets)
    for number, row in roster_rows(plan):
        if row.get("role", "") == "coordinator":
            continue
        target = row.get("run-book file", "").strip("`")
        if not target or target == "none" or not Path(target).expanduser().exists():
            report.add(
                8, plan.name, number,
                f"Roster row {row.get('agent', '?')} names no existing run-book file",
            )  # fmt: skip
    if state is None or who != "coordinator":
        return
    agents = {row.get("agent") for _, row in roster_rows(plan)}
    for entry in state["files"]:
        if entry["units"] and entry["reader"] not in agents:
            report.add(
                8, plan.name, None,
                f"no Roster row names the agent '{entry['reader']}' that {entry['name']} is "
                "written for; `runbook file new` with its name sets the reader",
            )  # fmt: skip
    for entry in state["subplans"]:
        if subplan_owner(runbook, entry["name"]) is None:
            report.add(
                9, plan.name, None, f"no Roster row reads 'subplan {entry['name']}' under owns"
            )
    for line in st.worker_units(state):
        holders = [entry["name"] for entry in state["files"] if line["id"] in entry["units"]]
        if len(holders) != 1:
            report.add(
                8, plan.name, None,
                f"unit {line['id']} is listed in {len(holders)} worker files "
                f"({', '.join(holders) or 'none'}); list it in exactly one with "
                "`runbook file new --name FILE --reader AGENT --unit UNIT`",
            )  # fmt: skip


def check_subplans(
    report: Report, plan: Doc, runbook: Path, state: dict | None, recurse: bool
) -> None:
    children = (
        [Path(entry["runbook"]) for entry in state["subplans"]]
        if state is not None
        else st.subplan_dirs(runbook)
    )
    section = "\n".join(line for _, line in plan.sections.get("Subplans", []))
    for child in children:
        if not mentions(section, child):
            report.add(9, plan.name, plan.heading_line("Subplans"), f"## Subplans omits {child}")
        if not (child / st.PLAN_FILE).is_file():
            report.add(9, plan.name, None, f"the subplan {child} has no plan.md")
        elif recurse:
            report.problems += run(child)["problems"]


def check_waves(report: Report, plan: Doc, state: dict, units: list[dict]) -> dict[str, int]:
    computed = waves.compute(state)
    for problem in computed["problems"]:
        report.add(10, plan.name, None, f"waves: {problem}")
    placed = {
        unit: number for number, wave in enumerate(computed["waves"], start=1) for unit in wave
    }
    lanes = {entry["name"]: entry["units"] for entry in state["files"]}
    unit_names = {line["id"] for line in units}
    for number, line in plan.sections.get("Work", []):
        matched = WAVE_HEADING.match(line)
        if not matched:
            continue
        name, wave = matched.group(1), int(matched.group(2))
        if line.startswith("### Lane "):
            members = lanes.get(f"lane-{name}.md")
        else:
            members = [name] if name in unit_names else None
        if members is None:
            report.add(10, plan.name, number, f"{name} names no unit or lane")
            continue
        for unit in members:
            if placed.get(unit) != wave:
                report.add(
                    10, plan.name, number,
                    f"{unit} sits in wave {placed.get(unit)} by waves, not wave {wave}",
                )  # fmt: skip
    return placed


def check_ownership(report: Report, state: dict, units: list[dict], placed: dict[str, int]) -> None:
    owns = {line["id"]: line["owns"] for line in units}
    workers_by_wave: dict[int, dict[str, set[str]]] = {}
    for entry in state["files"]:
        for unit in entry["units"]:
            if unit in placed:
                wave = workers_by_wave.setdefault(placed[unit], {})
                wave.setdefault(entry["name"], set()).update(owns.get(unit, []))
    for entry in state["subplans"]:
        if entry["name"] in placed:
            owner = f"subplan {entry['name']}"
            workers_by_wave.setdefault(placed[entry["name"]], {})[owner] = set(owns[entry["name"]])
    isolation = next(
        (
            line["answer"]
            for line in state["readiness"]
            if line["kind"] == "size" and line["question"] == "isolation"
        ),
        "",
    )
    for wave, workers in sorted(workers_by_wave.items()):
        for left, right in combinations(sorted(workers), 2):
            shared = sorted(
                f"{a} / {b}" for a in workers[left] for b in workers[right] if st.overlap(a, b)
            )
            if shared:
                report.add(
                    11, st.PLAN_FILE, None,
                    f"wave {wave}: {left} and {right} both own {', '.join(shared)}",
                )  # fmt: skip
        if len(workers) >= 2 and (not isolation.strip() or isolation.strip() == ONE_AT_A_TIME):
            report.add(
                11, st.PLAN_FILE, None,
                f"wave {wave} runs {len(workers)} workers; the isolation size line must name "
                "the setup's mechanism",
            )  # fmt: skip


def command_lint(args: argparse.Namespace) -> int:
    runbook = st.absolute(args.runbook)
    if not runbook.is_dir():
        st.fail(st.EXIT_USAGE, f"--runbook: {runbook} is not a directory; pass a run book")
    report = run(runbook, recurse=not args.no_recurse)
    st.emit(report)
    return st.EXIT_OK if report["ok"] else st.EXIT_NO


def register(commands: argparse._SubParsersAction) -> None:
    parser = st.command(commands, "lint", "check the plan and worker files against their templates")
    st.runbook_flag(parser)
    parser.add_argument(
        "--no-recurse", action="store_true", help="leave nested run books under subplans/ unlinted"
    )
    parser.set_defaults(run=command_lint)
