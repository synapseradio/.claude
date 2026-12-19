"""Every rendered Markdown file of a run book, written from the stored JSON.

`files` returns each rendered file's text by its path relative to the run book:
`plan.md` in the lean or the brief form, `plan-documents/readiness.md`,
`logs/coordinator-log.md`, each unit's `unit.md` and `notes.md`, each
researcher's `question.md`, and each handoff note. The fixed words are the
templates' (`command-line.md` section 9); each bracket is filled from a stored
field or computed. An unset field renders as `(unset)`.
"""

import json
import re
from pathlib import Path

from runbook_cli import layout, store

SCRIPT = Path(__file__).resolve().parent.parent / "runbook.py"
REFERENCES = SCRIPT.parent.parent / "references"
UNSET = "(unset)"
PLACEHOLDER = re.compile(r"<[a-z][a-z-]*>")

ISOLATION = (
    "Each running worker owns files and regions no other running worker owns, and no "
    "worker's unfinished change reaches another worker's checks."
)
UNIT_REPORT = (
    "- report: one final message to the coordinator, opening `landed <SHA> <subject>` with "
    "your landed SHA, or `blocked: <question>`, then `base <SHA>` with your base SHA, then "
    "what changed, then what the next wave must know. A contract found wrong is reported, "
    "never changed."
)
LANE_REPORT = (
    "- report: once the lane has landed or a blocker stops it, one final message to the "
    "coordinator, opening `landed <SHA> <subject>` with your landed SHA, or "
    "`blocked: <question>`, then `base <SHA>` with your base SHA, then, where the setup gave "
    "you a branch, `branch <name>` and one of `rebase none`, `rebase clean`, or "
    "`rebase resolved <files>`, then what changed, then what the next wave must know. A "
    "contract found wrong is reported, never changed."
)
LEAVE_UNDONE = (
    "- leave undone: a push; a check, suite, or formatter run over files outside your owns "
    "line; an edit outside your owns line, a shared file such as a README or a module holding "
    "a contract included, which goes to the coordinator in a message; an end to your turn "
    "while a command you started still runs in the background; a revert or hand edit of what "
    "a formatter or linter changed, since every such change, in a file outside your owns line "
    "too, stays as the tool left it and goes into your commit"
)
PROMPTS = (
    "Each agent's prompt holds a greeting naming its role, the work sentence of its Roster "
    "row, the Glossary lines for the terms it uses with the `runbook` line among them, its own "
    "Roster row and every other agent's name and owned paths in a `<roster>` tag, Shared "
    "conventions in a `<conventions>` tag, the values that fill its placeholders, and the line "
    '"Read <its run-book file\'s absolute path> first; it holds your work." Hand each '
    "run-book file over by path, unread. Pass each agent's model and effort on the spawn call."
)
SIMPLIFY = (
    'send whoever started you the message "every worker landed; the simplify run is yours", '
    "after which that agent runs the skill once over the source code the workers landed, from "
    "the trunk commit at planning to the trunk's tip, makes each change it calls for, and "
    "commits them on the trunk, before the suites and before any push; landed changes holding "
    "only prose get no run"
)


def text(value: object) -> str:
    return value if isinstance(value, str) and value else UNSET


def document(lines: list[str]) -> str:
    """The lines joined into a file's text, ending in one newline."""
    return "\n".join(lines) + "\n"


def contract_users(view: View, contract_id: str, verb: str) -> list[str]:
    """The leaves whose `verb` list (`provides` or `consumes`) names `contract_id`."""
    return [
        leaf for leaf in store.leaves(view.state) if contract_id in view.unit(leaf).get(verb, [])
    ]


def listed(values: list[str] | None) -> str:
    return ", ".join(values) if values else "none"


def code_list(values: list[str] | None) -> str:
    return ", ".join(f"`{value}`" for value in values) if values else "none"


def check_text(check: dict | None) -> str:
    if not check:
        return UNSET
    return f"`{check['command']}`, passing with {check['result']}"


def dated_text(entry: dict) -> str:
    return f"`{entry['command']}`: {entry['result']}, run {entry['date']}"


class View:
    """The state with the run book's absolute paths, as each renderer reads it."""

    def __init__(self, runbook: Path, state: dict) -> None:
        self.runbook = runbook
        self.state = state
        self.plan = state["plan"]

    def path(self, relative: str) -> str:
        return str(self.runbook / relative)

    def unit_path(self, name: str) -> str:
        return self.path(store.unit_file(self.state, name))

    def unit(self, name: str) -> dict:
        return store.unit(self.state, name)

    def wave_label(self, name: str) -> str:
        span = store.wave_span(self.state, name)
        if span is None:
            return "wave (unset)"
        first, last = span
        return f"wave {first}" if first == last else f"waves {first} to {last}"

    def first_wave(self, entry: dict) -> int | None:
        if entry["role"] == "researcher":
            return entry.get("wave")
        numbers = [store.wave_of(self.state, leaf) for leaf in store.held_leaves(self.state, entry)]
        known = [number for number in numbers if number is not None]
        return min(known) if known else None

    def trunk(self) -> str:
        repositories = store.repositories(self.state)
        return repositories[0]["trunk"] if repositories and repositories[0]["trunk"] else UNSET

    def root(self) -> str:
        repositories = store.repositories(self.state)
        return repositories[0]["root"] if repositories else self.state["directory"]

    def prefix(self) -> str:
        return f"uv run --python 3.15 --no-project {SCRIPT}"

    def run_line(self) -> str:
        return f"Run: read `{REFERENCES}/hand-over.md` and follow it before any edit."

    def lane_of(self, leaf: str) -> str:
        holder = store.holder(self.state, leaf)
        if holder is None:
            return leaf
        return holder.get("lane") or holder["name"]


def stories(view: View) -> list[str]:
    lines = []
    for entry in store.records(view.state, "story"):
        lines += [f"- {entry['id']}: {entry['text']}", f"  - Done when: {entry['done_when']}"]
    return lines


def story_checks(view: View) -> list[str]:
    return [
        f"- {entry['id']}: {check_text(entry.get('check'))}; it could pass with the defect "
        f"present where {entry['check']['false_pass']}"
        if entry.get("check")
        else f"- {entry['id']}: {UNSET}"
        for entry in store.records(view.state, "story")
    ]


def verification(view: View) -> list[str]:
    suite = view.plan.get("suite")
    lines = [*story_checks(view), f"- suite: {check_text(suite)}"]
    lines += [
        f"- left to a person: {entry['steps']}; passing result: {entry['result']}"
        for entry in view.plan.get("person_checks") or []
    ]
    return lines


def glossary_terms(view: View) -> list[str]:
    return [f"- {entry['term']}: {entry['meaning']}" for entry in view.plan.get("glossary") or []]


def further(entry: dict) -> list[str]:
    return [f"- {line['label']}: {line['text']}" for line in entry.get("further") or []]


def lean_contracts(view: View) -> list[str]:
    contracts = store.records(view.state, "contract")
    if not contracts:
        return [f"None: {text(view.plan.get('contracts_none'))}"]
    lines: list[str] = []
    for entry in contracts:
        change = "becomes the form below" if entry.get("change") == "becomes" else "stays as it is"
        lines += [
            f"- {entry['id']}, in `{text(entry.get('declared_in'))}`, {change}; relied on by "
            f"{text(entry.get('relied_on_by'))}",
            "",
            f"  ```{entry.get('language', 'text')}",
            *[f"  {line}" for line in text(entry.get("statement")).splitlines()],
            "  ```",
            "",
        ]
    return lines[:-1]


def lean_plan(view: View) -> str:
    plan = view.plan
    units = store.records(view.state, "unit")
    entry = units[0] if units else {}
    lines = [
        f"# {text(plan.get('title'))}",
        "",
        f"Goal: {text(plan.get('goal'))}",
        "",
        view.run_line(),
        "",
        "## Glossary",
        "",
        f"- root: {view.root()}",
        f"- branch: {text(plan.get('branch'))}",
        f"- run book: {view.runbook}. It holds this plan as `plan.md`, which is the one place "
        "the plan changes: read it with `runbook plan read` and change it with "
        "`runbook plan set`. It holds documents under `plan-documents/` and one directory per "
        "unit under `units/`. The run book sits outside every commit.",
        f"- `runbook`: the command prefix `{view.prefix()}`. Every `runbook` command in this "
        "plan is this prefix, then the command.",
        *glossary_terms(view),
        "",
        "## Target outcomes",
        "",
        *stories(view),
        "",
        "## Boundaries",
        "",
        *lean_contracts(view),
        "",
        "## Work",
        "",
        "You make this change yourself, as one commit.",
        "",
        "| path | symbol | change |",
        "| --- | --- | --- |",
        *[
            f"| {edit['path']} | {edit['symbol']} | {edit['change']} |"
            for edit in entry.get("edits") or []
        ],
        "",
        f"- known in advance: {text(entry.get('known_in_advance'))}",
        *further(entry),
        f"- test first: {text(entry.get('test_first'))}",
        f"- check: {text(entry.get('check'))}",
        f"- commit: {text(entry.get('commit'))}",
        "",
        "## Constraints",
        "",
        text(plan.get("constraints")),
        "",
        "## Verification",
        "",
        "- before the work: "
        + ("; ".join(dated_text(e) for e in plan.get("tooling") or []) or UNSET),
        *verification(view),
    ]
    return document(lines)


def shape_line(view: View) -> str:
    state = view.state
    leaves = store.leaves(state)
    waves = len(store.stored_waves(state))
    who = {
        "coordinator": "worked by a coordinator, you coordinating named workers",
        "session": "worked by the session that holds this plan",
        "undecided": "worked by an agent not yet decided",
    }[store.worked_by(state)]
    parts = [f"{len(leaves)} units in {waves} waves, {who}"]
    isolation = store.size_answer(state, "isolation")
    if isolation == "one-at-a-time":
        parts.append("one worker at a time")
    elif isolation:
        parts.append(f"each worker in a workspace of its own, by {isolation}")
    repos = store.size_answer(state, "repos")
    count = len(store.repositories(state))
    parts.append(f"across {count} repositories" if repos == "several" else "in one repository")
    sessions = store.size_answer(state, "sessions")
    session_count = len(view.plan.get("sessions") or [])
    parts.append(f"across {session_count} sessions" if sessions == "several" else "in one session")
    return "Shape: " + ", ".join(parts) + "."


def brief_glossary(view: View) -> list[str]:
    lines = [
        f"- run book: {view.runbook}. It holds this plan as `plan.md`, which is the one place "
        "the plan changes: read it with `runbook plan read` and change it with "
        "`runbook plan set`. It holds documents under `plan-documents/`, one directory per unit "
        "under `units/`, one per researcher under `questions/`, and the run log under `logs/`. "
        "It sits outside every commit.",
        f"- `runbook`: the command prefix `{view.prefix()}`. Every `runbook` command in this "
        "plan and in the run book's files is this prefix, then the command.",
    ]
    if store.worked_by(view.state) == "coordinator":
        lines += [
            "- run log: `logs/coordinator-log.md` in the run book, which the script writes from "
            "the events of `runbook run start`, `runbook worker spawn`, `runbook worker report`, "
            "`runbook unit land`, `runbook run check`, `runbook wave end`, `runbook run finish`, "
            "and `runbook run stop`",
            "- advisor: the session's main agent, which started the coordinator of the plan a "
            "person approved. It reads the run book through `runbook status` and the read "
            "commands, opens a unit's directory only when a question names it, and alone "
            "reaches a person.",
        ]
    lines += glossary_terms(view)
    lines.append(f"- root: {view.root()}")
    repositories = store.repositories(view.state)
    if repositories:
        first = repositories[0]
        lines.append(f"- trunk: {text(first['trunk'])}, at commit {first['base_sha']} at planning")
    return lines


def contract_owner(view: View, entry: dict) -> str:
    declared = entry.get("declared_in")
    owner = next(
        (
            leaf
            for leaf in store.leaves(view.state)
            if declared
            and any(path.partition("#")[0] == declared for path in view.unit(leaf)["owns"])
        ),
        None,
    )
    return f"`{text(declared)}`, owned by {owner or 'no unit'}"


def brief_contracts(view: View) -> list[str]:
    contracts = store.records(view.state, "contract")
    if not contracts:
        return [f"None: {text(view.plan.get('contracts_none'))}"]
    lines: list[str] = []
    for entry in contracts:
        consumers = contract_users(view, entry["id"], "consumes")
        status = (
            "fixed" if entry["status"] == "fixed" else f"open: {text(entry.get('open_detail'))}"
        )
        lines += [
            f"### {entry['id']}",
            "",
            f"- owner: {contract_owner(view, entry)}",
            f"- consumers: {listed(consumers)}",
            f"- status: {status}",
            "",
            f"```{entry.get('language', 'text')}",
            text(entry.get("statement")),
            "```",
            "",
        ]
    return lines[:-1]


def module_map(view: View) -> list[str]:
    state = view.state
    rows = [
        f"  [{name}]  {', '.join(view.unit(name)['owns'])}  {view.wave_label(name)}"
        for name in store.entry_order(state, store.children(state, None))
    ]
    rows += [
        f"  ({entry['name']})  {entry['path']}  unchanged"
        for entry in view.plan.get("unchanged_modules") or []
    ]
    relations = []
    for entry in store.records(state, "contract"):
        providers = contract_users(view, entry["id"], "provides")
        consumers = contract_users(view, entry["id"], "consumes")
        relations += [
            f"  [{provider}] --> [{consumer}] : {entry['id']}, {text(entry.get('data'))}"
            for provider in providers
            for consumer in consumers
        ]
    return [
        "```text",
        "modules: a name in square brackets is a unit this plan changes, a name in round "
        "brackets is code it leaves alone",
        *rows,
        "",
        "relations: provider --> consumer : contract, and the data that crosses",
        *relations,
        "```",
    ]


def roster(view: View) -> list[str]:
    rows = [
        "| agent | role | work | type, model, effort | owns | starts in | reports to | run-book file |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
        f"| you | coordinator | runs this plan | {text(view.plan.get('coordinator_agent_type'))}, "
        "sonnet, medium | this plan | wave 1 | the advisor | none |",
    ]
    for entry in view.state["workers"]:
        if entry["role"] == "researcher":
            owns = "question"
            files = view.path(layout.question_file(entry["name"]))
        else:
            owns = (
                f"lane {entry['lane']}" if entry.get("lane") else f"units {listed(entry['units'])}"
            )
            files = ", ".join(view.unit_path(name) for name in entry["units"])
        first = view.first_wave(entry)
        rows.append(
            f"| {entry['name']} | {entry['role']} | {entry['work']} | {entry['agent_type']}, "
            f"{entry['model']}, {entry['effort']} | {owns} | wave {first or UNSET} | you | {files} |"
        )
    return rows


def wave_steps(view: View) -> list[str]:
    state = view.state
    stored = store.stored_waves(state)
    steps = {entry["wave"]: entry for entry in view.plan.get("waves") or []}
    one_at_a_time = store.size_answer(state, "isolation") == "one-at-a-time"
    firsts = [(entry["name"], view.first_wave(entry)) for entry in state["workers"]]
    lines: list[str] = []
    for number, members in enumerate(stored, start=1):
        step = steps.get(number, {})
        starting = [name for name, first in firsts if first == number]
        if not starting:
            start = "no agent starts in this wave"
        elif one_at_a_time:
            start = f"{listed(starting)}, one at a time"
        else:
            start = f"{listed(starting)}, all in one message, in the background"
        create = step.get("create")
        lines += [
            f"Wave {number}: {listed(members)}",
            "",
            f"1. before: {text(step.get('before'))}",
            f"2. create: {'; '.join(create) if create else 'nothing to create'}",
            f"3. start: {start}",
            "4. while they run: wait for reports, and act only by the Messages table",
            f"5. ends when: {text(step.get('ends_when'))}",
            "",
        ]
    return lines[:-1] if lines else ["No wave is stored yet."]


def coordination(view: View) -> list[str]:
    kinds = view.plan.get("escalation_kinds") or []
    further_kinds = "".join(f", {kind}" for kind in kinds)
    return [
        "## Coordination",
        "",
        "### Roster",
        "",
        *roster(view),
        "",
        "### Shared conventions",
        "",
        *([f"- {entry}" for entry in view.plan.get("conventions") or []] or ["None."]),
        "",
        "### Prompts",
        "",
        PROMPTS,
        "",
        "### Waves",
        "",
        *wave_steps(view),
        "",
        "### Messages",
        "",
        "| event | from | to | holds |",
        "| --- | --- | --- | --- |",
        *[
            f"| {e['event']} | {e['from']} | {e['to']} | {e['holds']} |"
            for e in view.plan.get("messages") or []
        ],
        "",
        "Every final report opens `landed <SHA> <subject>` or `blocked: <question>`, then "
        "`base <SHA>`, then what changed, then what the next wave must know.",
        "",
        "### Escalation",
        "",
        "- A question this plan's text answers, or one a command or a read settles: answer it "
        "from the quoted line, or run or read it and answer.",
        "- Everything else goes to whoever started you, by message, as the Messages table "
        "states: a choice among approaches, a change to any contract, a change to who owns a "
        "path, a change to the order of waves, a question about what an outcome means"
        f"{further_kinds}. Mark as a person's to settle each one that drops or changes a target "
        "outcome, and any deletion, push, or publication this plan's text does not hold word "
        "for word.",
        "- While a question is out, stop only the workers it concerns.",
    ]


def waits_text(entry: dict) -> str:
    waits = entry.get("waits") or []
    return "; ".join(f"{wait['unit']}, for {wait['needs']}" for wait in waits) or "none"


def unit_entry(view: View, name: str) -> list[str]:
    entry = view.unit(name)
    holder = store.holder(view.state, name)
    return [
        f"### {name} ({view.wave_label(name)})",
        "",
        f"- worker: {holder['name'] if holder else 'none'}",
        f"- makes true: {text(entry.get('makes_true'))}",
        f"- owns: {code_list(entry['owns'])}",
        f"- provides: {listed(entry.get('provides'))}",
        f"- consumes: {listed(entry.get('consumes'))}",
        f"- waits on: {waits_text(entry)}",
        f"- run-book file: {view.unit_path(name)}; hand it to the worker by path, unread",
    ]


def lane_waits(view: View, entry: dict) -> str:
    state = view.state
    held = set(store.held_leaves(state, entry))
    found: list[str] = []
    for leaf in store.held_leaves(state, entry):
        for holder_name in store.chain(state, leaf):
            for wait in view.unit(holder_name).get("waits") or []:
                for awaited in store.leaves_under(state, wait["unit"]):
                    if awaited in held:
                        continue
                    line = f"{view.lane_of(awaited)}, for {wait['needs']}"
                    if line not in found:
                        found.append(line)
    return "; ".join(found) or "none"


def lane_entry(view: View, entry: dict) -> list[str]:
    state = view.state
    leaves = store.held_leaves(state, entry)
    early = entry.get("early_start")
    owns = [path for leaf in leaves for path in view.unit(leaf)["owns"]]
    provides = [c for leaf in leaves for c in view.unit(leaf).get("provides", [])]
    consumes = [c for leaf in leaves for c in view.unit(leaf).get("consumes", [])]
    early_line = (
        f"red tests against fixed contracts, with this lane's workspace made in the create "
        f"step of wave {early['wave']}; message the worker as each awaited lane lands"
        if early
        else "none"
    )
    return [
        f"### Lane {entry['lane']} (wave {view.first_wave(entry) or UNSET})",
        "",
        f"- worker: {entry['name']}",
        f"- units: {listed(entry['units'])}",
        "- makes true:",
        *[f"  - {leaf}: {text(view.unit(leaf).get('makes_true'))}" for leaf in leaves],
        f"- owns: {code_list(list(dict.fromkeys(owns)))}",
        f"- provides: {listed(list(dict.fromkeys(provides)))}",
        f"- consumes: {listed(list(dict.fromkeys(consumes)))}",
        f"- waits on: {lane_waits(view, entry)}",
        f"- early start: {early_line}",
        f"- base: {text(entry.get('base'))}",
        f"- workspace: {'; '.join(entry.get('workspace') or []) or UNSET}; put the absolute "
        "path it gives into the worker's prompt as `<workspace>`",
        "- run-book file: "
        + ", ".join(view.unit_path(name) for name in entry["units"])
        + "; hand each to the worker by path, unread",
    ]


def finish_block(view: View) -> list[str]:
    finish = view.plan.get("finish") or {}
    suites = "; ".join(check_text(s) for s in finish.get("suites") or []) or UNSET
    outcomes = "; ".join(
        check_text(entry["check"])
        for entry in store.records(view.state, "story")
        if entry.get("check")
    )
    simplify = finish.get("simplify")
    return [
        "### Finish",
        "",
        "- after: every worker lands, each leaf unit with a landing that `runbook unit land` "
        "recorded",
        f"- on the trunk: {text(finish.get('on_trunk'))}",
        f"- simplify: {SIMPLIFY if simplify else 'none' if simplify is False else UNSET}",
        f"- suites: {suites}",
        f"- outcomes: {outcomes or UNSET}; record each result with `runbook run check`",
        "- report: one line per leaf unit, from its landing as `runbook unit land` printed it: "
        "the unit, its worker, the landed SHA and subject, the base SHA, the range between "
        "them, and the diff command, which shows that unit's whole change; the branch and the "
        "rebase outcome where the landing holds them. Name each leaf unit that has no landing.",
    ]


def entries(view: View, top: list[str]) -> list[str]:
    """The Work entries of the top-level units `top`: a lane entry per lane, else a unit entry."""
    state = view.state
    lane_workers = [w for w in store.workers(state) if w.get("lane") and w["role"] != "researcher"]
    blocks: list[list[str]] = []
    shown: set[str] = set()
    for name in store.entry_order(state, top):
        holder = store.holder(state, name)
        if holder is not None and holder in lane_workers:
            if holder["name"] not in shown:
                shown.add(holder["name"])
                blocks.append(lane_entry(view, holder))
        else:
            blocks.append(unit_entry(view, name))
    lines: list[str] = []
    for block in blocks:
        lines += [*block, ""]
    return lines[:-1]


def repository_block(view: View, entry: dict) -> list[str]:
    state = view.state
    recorded = next((r for r in store.repositories(state) if r["root"] == entry["root"]), None)
    here = [e["id"] for e in store.records(state, "unit") if e.get("repository") == entry["name"]]
    elsewhere = [
        e["id"]
        for e in store.records(state, "unit")
        if e.get("repository") and e.get("repository") != entry["name"]
    ]

    def crossing(mine: str, theirs: str) -> list[str]:
        return [
            c["id"]
            for c in store.records(state, "contract")
            if any(c["id"] in view.unit(u).get(mine, []) for u in here)
            and any(c["id"] in view.unit(u).get(theirs, []) for u in elsewhere)
        ]

    workers = [
        w["name"]
        for w in store.workers(state)
        if w["role"] != "researcher"
        and store.held_leaves(state, w)
        and all(
            view.unit(leaf).get("repository") == entry["name"]
            for leaf in store.held_leaves(state, w)
        )
    ]
    trunk = (
        f"{text(recorded['trunk'])}, at commit {recorded['base_sha']} at planning"
        if recorded
        else UNSET
    )
    top = [name for name in here if not view.unit(name).get("parent")]
    return [
        f"### Repository {entry['name']}",
        "",
        f"- root: {entry['root']}",
        f"- trunk: {trunk}",
        f"- ships: {entry['ships']}",
        f"- provides: {listed(crossing('provides', 'consumes'))}",
        f"- consumes: {listed(crossing('consumes', 'provides'))}; {entry['reaches']}",
        f"- rules: {entry['rules']}",
        f"- checks: {'; '.join(dated_text(c) for c in entry['checks']) or 'none'}",
        f"- workers: {listed(workers)}",
        "- work:",
        "",
        *entries(view, top),
    ]


def work_part(view: View) -> list[str]:
    state = view.state
    stored = store.stored_waves(state)
    lines = [
        *[f"- wave {number}: {listed(members)}" for number, members in enumerate(stored, start=1)],
    ] or ["No wave is stored yet."]
    lines.append("")
    top = store.children(state, None)
    if store.size_answer(state, "repos") == "several":
        placed: set[str] = set()
        for entry in view.plan.get("repositories") or []:
            block = repository_block(view, entry)
            placed.update(
                e["id"]
                for e in store.records(state, "unit")
                if e.get("repository") == entry["name"]
            )
            lines += [*block, ""]
        rest = [name for name in top if name not in placed]
        if rest:
            lines += [*entries(view, rest), ""]
    else:
        lines += [*entries(view, top), ""]
    if store.size_answer(state, "sessions") == "several":
        for session in view.plan.get("sessions") or []:
            lines += [
                f"### Session {session['name']}",
                "",
                f"- units: {listed(session['units'])}",
                f"- closes with: the handoff note `{layout.handoff_file(session['name'])}`, "
                "written with `runbook handoff write` and read by the next session with "
                "`runbook handoff read`",
                "",
            ]
    if store.worked_by(state) == "coordinator":
        lines += [*finish_block(view), ""]
    return lines[:-1]


def brief_plan(view: View) -> str:
    plan = view.plan
    state = view.state
    starting = " ".join(
        part for part in (text(plan.get("early_stops")), text(plan.get("starting_state")))
    )
    lines = [
        f"# {text(plan.get('title'))}",
        "",
        f"Goal: {text(plan.get('goal'))}",
        "",
        view.run_line(),
        "",
        shape_line(view),
        "",
        "## Glossary",
        "",
        *brief_glossary(view),
        "",
        "## Target outcomes",
        "",
        *stories(view),
        "",
        starting,
        "",
        "## Perspective",
        "",
        text(plan.get("perspective")),
        "",
        "## Task",
        "",
        text(plan.get("task")),
        "",
    ]
    if plan.get("read_first"):
        lines += [
            "## Read first",
            "",
            *[f"- {e['document']}: {e['sections']}" for e in plan["read_first"]],
            "",
        ]
    decisions = store.records(state, "decision")
    if decisions:
        lines += [
            "## Decisions",
            "",
            "| decision | source |",
            "| --- | --- |",
            *[
                f"| {d['text']} | {d['source']}"
                + (f": {d['where']}" if d.get("where") else "")
                + " |"
                for d in decisions
            ],
            "",
        ]
    if plan.get("amendments"):
        lines += ["## Amendments", "", *[f"- {a}" for a in plan["amendments"]], ""]
    if len(store.records(state, "unit")) >= 3:
        lines += ["## Module map", "", *module_map(view), ""]
    lines += ["## Contracts", "", *brief_contracts(view), ""]
    if store.worked_by(state) == "coordinator":
        lines += [*coordination(view), ""]
    lines += [
        "## Work",
        "",
        *work_part(view),
        "",
        "## Tooling",
        "",
        *([f"- {dated_text(e)}" for e in plan.get("tooling") or []] or [f"- {UNSET}"]),
        "",
        "## Constraints",
        "",
        text(plan.get("constraints")),
        "",
        "## Invitations",
        "",
        text(plan.get("invitations")),
        "",
        "## Verification",
        "",
        *verification(view),
    ]
    return document(lines)


def header(
    view: View, title: str, reader: str | None, body: list[str], unit: str | None
) -> list[str]:
    rb = view.runbook
    plan_path = view.path(layout.PLAN)
    if unit is not None:
        entry = view.unit(unit)
        contracts = list(dict.fromkeys([*entry.get("provides", []), *entry.get("consumes", [])]))
        parts = "Glossary, Constraints, and Shared conventions"
        if contracts:
            parts = (
                f"Glossary, Constraints, Shared conventions, and the contracts {listed(contracts)}"
            )
        plan_line = (
            f"- plan: {plan_path}; before the rest of this file, read its {parts}, all of which "
            f"`runbook unit read --runbook {rb}` returns for the unit `{unit}`"
        )
        output = (
            f"- output: keep each command's output and each log with `runbook log put "
            f"--runbook {rb}` under the unit `{unit}`, and hand on a result another unit reads "
            "with `runbook context put` under the same unit"
        )
        open_line = (
            f"- run book: {rb}. Of its unit directories, open this one alone, and leave every "
            "other unit's directory unopened, apart from a context file read with "
            "`runbook context read`."
        )
    else:
        plan_line = (
            f"- plan: {plan_path}; before the rest of this file, read its Glossary, "
            f"Constraints, and Shared conventions, all of which `runbook worker read "
            f"--runbook {rb}` returns for your Roster name"
        )
        output = (
            "- output: send each command's output to a file under `/tmp`; a data file the "
            "consuming unit needs goes into that unit's `context/` with `runbook context put`"
        )
        open_line = (
            f"- run book: {rb}. Open no unit's directory, apart from a context file read with "
            "`runbook context read`."
        )
    placeholders = list(dict.fromkeys(PLACEHOLDER.findall("\n".join(body))))
    lines = [f"# {title}", ""]
    if reader is not None:
        lines.append(f"- reader: {reader}")
    lines += [
        "- not needed by: the coordinator and every other agent; each works from the plan alone",
        plan_line,
        open_line,
        output,
    ]
    if unit is not None:
        lines.append(
            f"- notes: add each decision you make that a later agent on the same unit would need "
            f"with `runbook unit note --runbook {rb}` under the unit `{unit}`, so a fresh agent "
            "on it carries on from them"
        )
    lines.append(f"- filled by your prompt: {listed(placeholders)}")
    return lines


def work_lines(entry: dict, delegates: bool) -> list[str]:
    lines = [
        "## Work",
        "",
        f"### {entry['id']}",
        "",
        "- makes true:",
        *([f"  - {b}" for b in entry.get("behaviors") or []] or [f"  - {UNSET}"]),
        f"- owes: {text(entry.get('owes'))}",
        f"- known in advance: {entry.get('known_in_advance') or 'none'}",
        *further(entry),
    ]
    if delegates:
        lines.append(f"- delegates: {entry.get('delegates') or 'none'}")
    lines.append(f"- yours to settle: {text(entry.get('settle'))}")
    return lines


def unit_body(view: View, entry: dict, holder: dict | None) -> list[str]:
    lines = [f"- owns: {code_list(entry['owns'])}"]
    if holder is not None:
        lines += [
            f"- checks: {check_text(holder.get('checks'))}; leave unrun the full suite, other "
            f"units' tests, and what the commit hook runs: {text(holder.get('hook_runs'))}",
            "- commit and land: before your first change, note the commit your work starts from "
            "as your base SHA. Once the checks pass, commit your change as one commit on "
            f"{view.trunk()}, {text(holder.get('commit_rule'))}, and note that commit as your "
            "landed SHA.",
            UNIT_REPORT,
        ]
    return [*lines, "", *work_lines(entry, delegates=True)]


def lane_body(view: View, entry: dict, holder: dict) -> list[str]:
    early = holder.get("early_start")
    early_line = (
        "write your red tests as soon as `<workspace>` exists, against the fixed contracts "
        "alone; when the coordinator messages that an awaited lane landed, bring the trunk's "
        f"new commits into `<workspace>` before the rest with `{early['sync']}`"
        if early
        else "none"
    )
    return [
        f"- provisioning: {holder.get('provisioning') or 'none'}",
        f"- owns: {code_list(entry['owns'])}",
        f"- isolation: you work in `<workspace>` and nowhere else. {ISOLATION} "
        f"{text(holder.get('isolation_rules'))}",
        f"- checks: {check_text(holder.get('checks'))}, each run in the foreground from "
        "`<workspace>`; leave unrun the full suite, other lanes' tests, and what the commit "
        f"hook runs: {text(holder.get('hook_runs'))}",
        LEAVE_UNDONE,
        f"- skills: {holder.get('skills') or 'none'}",
        f"- delegates: {holder.get('delegates') or 'none'}; you write each one's prompt, each "
        "works only inside `<workspace>` on this lane's files, and each reports to you",
        f"- early start: {early_line}",
        "- commit and land: before your first change, note the commit `<workspace>` starts "
        f"from as your base SHA. Once the checks pass, land this unit's change on "
        f"{view.trunk()} as one commit: {text(holder.get('landing_steps'))}. Note the commit "
        "your change became on the trunk as your landed SHA. You alone answer for "
        "`<workspace>`: every change, commit, check, and landing step in it is yours. A command "
        "you cannot run goes to the coordinator, whole, in a message.",
        LANE_REPORT,
        "",
        *work_lines(entry, delegates=False),
    ]


def held_entries(view: View, name: str) -> list[str]:
    lines = [f"- owns: {code_list(view.unit(name)['owns'])}", "", "## Units", ""]
    for child in store.entry_order(view.state, store.children(view.state, name)):
        lines += [*unit_entry(view, child), ""]
    return lines[:-1]


def session_of(view: View, name: str) -> str | None:
    chain = set(store.chain(view.state, name))
    return next(
        (s["name"] for s in view.plan.get("sessions") or [] if chain & set(s["units"])), None
    )


def unit_file(view: View, name: str) -> str:
    entry = view.unit(name)
    holder = store.holder(view.state, name)
    if not store.is_leaf(view.state, name):
        body = held_entries(view, name)
    elif holder is not None and holder.get("lane"):
        body = lane_body(view, entry, holder)
    else:
        body = unit_body(view, entry, holder)
    summary = holder.get("summary") if holder is not None else None
    title = f"{name}: {summary or entry['changes']}"
    reader = holder["name"] if holder is not None else session_of(view, name)
    lines = [*header(view, title, reader, body, name), "", *body]
    return document(lines)


def question_file(view: View, entry: dict) -> str:
    rb = view.runbook
    body = [
        f"- question: {text(entry.get('question'))}",
        f"- writes to: `answer.md` in {view.path(layout.question_dir(entry['name']))}, through "
        f"`runbook answer put --runbook {rb}` with your Roster name, the answer below the object",
        f"- consumed by: {text(entry.get('consumed_by'))}",
        "- report: one final message to the coordinator, holding the answer and the path "
        "`runbook answer put` returned",
    ]
    title = f"{entry['name']}: {text(entry.get('summary'))}"
    lines = [*header(view, title, entry["name"], body, None), "", *body]
    return document(lines)


def notes_file(name: str, notes: list[dict]) -> str:
    lines = [f"# Notes on {name}", "", *[f"- {n['at']}: {n['note']}" for n in notes]]
    return document(lines)


def handoff_file(view: View, entry: dict) -> str:
    note = entry["note"]
    run = view.state["run"]
    run_text = run["state"] + (f", wave {run['wave']}" if run.get("wave") else "")
    landed = "; ".join(
        f"{item['sha']} {item['subject']} (base {item['base']})" for item in note["landed"]
    )
    lines = [
        f"# Handoff after {note['session']}, {entry['written_on']}",
        "",
        f"- plan: {view.path(layout.PLAN)}, starting at {note['starts_at']}",
        f"- run: {run_text}",
        f"- landed: {landed or 'none'}",
        f"- state: {note['state']}",
        f"- waiting on: {note['waiting_on']}",
        f"- learned: {'; '.join(note['learned']) or 'none'}",
        f"- changed: {'; '.join(note['changed']) or 'none'}",
        f"- open: {'; '.join(note['open']) or 'none'}",
        f"- first step: {note['first_step']}",
    ]
    return document(lines)


def fields_text(entry: dict, skip: tuple[str, ...]) -> str:
    return " | ".join(
        f"{key}: {json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value}"
        for key, value in entry.items()
        if key not in skip
    )


def readiness(state: dict) -> str:
    planning = state["planning"]
    head = f"- stage: {planning['stage']}"
    if planning["stage"] == "planning":
        head += f" | pass: {planning['pass']} | wait: {fields_text(planning['wait'], ())}"
    lines = ["# Readiness", "", "Rendered from the run book's stored records.", "", head]
    lines += [
        f"- {entry['kind']} {entry['id']}: {fields_text(entry, ('kind', 'id'))}"
        for entry in state["records"]
    ]
    return document(lines)


def coordinator_log(state: dict) -> str:
    lines = ["# Coordinator log", "", "Rendered from the run's stored events.", ""]
    lines += [
        f"- {event['at']} {event['kind']}: {fields_text(event, ('at', 'kind'))}"
        for event in state["events"]
    ]
    return document(lines)


def files(runbook: Path, state: dict) -> dict[str, str]:
    """Every rendered file's text, keyed by its path relative to the run book."""
    view = View(runbook, state)
    rendered = {
        layout.PLAN: lean_plan(view) if store.form(state) == "lean" else brief_plan(view),
        layout.READINESS: readiness(state),
        layout.LOG: coordinator_log(state),
    }
    for entry in store.records(state, "unit"):
        name = entry["id"]
        rendered[store.unit_file(state, name)] = unit_file(view, name)
        notes = store.work(state, name)["notes"]
        if notes:
            rendered[layout.notes_file(store.chain(state, name))] = notes_file(name, notes)
    for entry in store.workers(state, "researcher"):
        rendered[layout.question_file(entry["name"])] = question_file(view, entry)
    for entry in state["handoffs"]:
        rendered[layout.handoff_file(entry["session"])] = handoff_file(view, entry)
    return rendered
