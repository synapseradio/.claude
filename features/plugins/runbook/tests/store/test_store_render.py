"""Each rendered Markdown file against a stored expectation: `command-line.md` sections 1.5 and 9.

Two invented plans fill every field their form renders: `meter-lean`, which one
session works itself, and `meter-brief`, which a coordinator runs across two
repositories and two sessions. Each expectation under `expected/` was read
line by line against section 9's rows. Paths, commits, and times that differ
per run stand as bracketed names in the expectations.
"""

import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

EXPECTED = Path(__file__).parent / "expected"
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00")


def normalized(cli, runbook: Path, text: str) -> str:
    """`text` with each per-run path, commit, and time named in brackets."""
    for repository in cli.state(runbook)["repositories"]:
        name = Path(repository["root"]).name
        text = text.replace(repository["root"], f"[root of {name}]")
        text = text.replace(repository["base_sha"], f"[commit of {name}]")
    text = text.replace(str(runbook), "[run book]")
    text = text.replace(str(cli.skill.resolve() / "scripts/runbook.py"), "[script]")
    text = text.replace(str(cli.skill.resolve() / "references"), "[references]")
    text = STAMP.sub("[time]", text)
    return text.replace(datetime.now(UTC).date().isoformat(), "[today]")


def calls(cli, runbook: Path, sequence: list[tuple[str, dict]]) -> None:
    for command, data in sequence:
        cli.ok(command, data, runbook=runbook)


def lean_plan(cli) -> Path:
    runbook = cli.open("meter-lean")
    calls(
        cli,
        runbook,
        [
            (
                "record add",
                {"kind": "intent", "text": "The usage meter draws in the terminal's own colours."},
            ),
            (
                "record set",
                {
                    "id": "intent-1",
                    "status": "confirmed",
                    "confirmed_by": {"who": "the user", "words": "yes, its own colours"},
                },
            ),
            (
                "record add",
                {"kind": "size", "question": "repos", "answer": "one", "fact": "term-app alone"},
            ),
            (
                "record add",
                {
                    "kind": "story",
                    "text": "As a reader of the usage meter, when my terminal uses a light theme, I want the bars in its own colours, so that I can read them.",
                    "done_when": "the bars take the theme's palette in a light terminal",
                    "check": {
                        "command": "bun test src/meter/palette.test.ts",
                        "result": "3 pass, 0 fail",
                        "false_pass": "a test that reads a fixed palette; the theme fixture closes that",
                    },
                },
            ),
            (
                "record add",
                {
                    "kind": "known",
                    "text": "The meter reads its colours from a table in render.tsx.",
                    "source": "src/meter/render.tsx:12",
                    "read_on": "2026-12-01",
                },
            ),
            (
                "record add",
                {
                    "kind": "contract",
                    "name": "palette-api",
                    "status": "fixed",
                    "boundary": "the palette module and the renderer",
                    "declared_in": "src/meter/palette.ts",
                    "language": "ts",
                    "statement": "export function colourOf(level: number): string",
                    "relied_on_by": "src/meter/render.tsx",
                    "change": "becomes",
                },
            ),
            (
                "record add",
                {
                    "kind": "unit",
                    "name": "palette",
                    "changes": "Move the colour table out of the render file into a module of its own.",
                    "owns": ["src/meter/palette.ts", "src/meter/render.tsx"],
                    "provides": ["palette-api"],
                    "makes_true": "The renderer asks the palette module for each bar's colour.",
                    "known_in_advance": "The table's eighth row is bright black, src/meter/render.tsx:20.",
                    "further": [
                        {"label": "order", "text": "Move the table before changing its callers."}
                    ],
                    "edits": [
                        {
                            "path": "src/meter/palette.ts",
                            "symbol": "colourOf",
                            "change": "new: reads the theme's sixteen colours",
                        },
                        {
                            "path": "src/meter/render.tsx",
                            "symbol": "none",
                            "change": "drops the colour table and calls colourOf",
                        },
                    ],
                    "test_first": "a light theme yields the theme's blue for level 1, and fails while the table is fixed",
                    "check": "bun test src/meter/palette.test.ts, 3 pass, catches a fixed table",
                    "commit": "one commit through the hooks, `feat(meter): read colours from the theme`",
                },
            ),
            (
                "plan set",
                {
                    "title": "The usage meter in the terminal's own colours, for people who read it",
                    "goal": "The usage meter draws each bar in the colour the terminal's theme gives its level.",
                    "branch": "theme-colours, built on trunk",
                    "glossary": [{"term": "level", "meaning": "a bar's fill, from 0 to 7"}],
                    "constraints": "The sixteen-colour fallback stays. A push waits for a person's word.",
                    "tooling": [
                        {"command": "bun test", "result": "214 pass, 0 fail", "date": "2026-12-01"}
                    ],
                    "suite": {"command": "bun test", "result": "0 fail"},
                    "person_checks": [
                        {"steps": "open the meter in a light terminal", "result": "every bar reads"}
                    ],
                },
            ),
        ],
    )
    cli.ok(
        "unit note",
        {"unit": "palette", "note": "colourOf clamps a level above 7 to 7."},
        runbook=runbook,
    )
    return runbook


TOKENS_WORKER = {
    "name": "tokens-worker",
    "role": "worker",
    "agent_type": "general-purpose",
    "model": "sonnet",
    "effort": "low",
    "work": "Adds the token type the palette colours.",
    "units": ["tokens"],
    "summary": "the token type",
    "checks": {"command": "bun test src/tokens.test.ts", "result": "0 fail"},
    "hook_runs": "biome format, biome lint, tsc",
    "commit_rule": "through the hooks, subject in the imperative",
}
COLOURS_WORKER = {
    "name": "colours-worker",
    "role": "worker",
    "agent_type": "general-purpose",
    "model": "opus",
    "effort": "medium",
    "work": "Moves the colour table into a palette and draws the legend from it.",
    "units": ["meter-colours"],
    "summary": "the meter's colours",
    "checks": {"command": "bun test src/meter", "result": "0 fail"},
    "hook_runs": "biome format, biome lint, tsc",
    "skills": "testing-software",
    "provisioning": "bun install",
    "lane": "colours",
    "base": "trunk as it stands when wave 2 begins",
    "workspace": ["wt switch --create colours --base trunk"],
    "isolation_rules": "A git worktree of its own, made by wt.",
    "landing_steps": "wt step squash trunk, then wt merge trunk",
    "early_start": {"wave": 1, "sync": "wt step rebase trunk"},
}
RESEARCHER = {
    "name": "contrast-reader",
    "role": "researcher",
    "agent_type": "general-purpose",
    "model": "sonnet",
    "effort": "low",
    "work": "Finds how bright black reads on a light background.",
    "wave": 1,
    "summary": "bright black's contrast",
    "question": "Does bright black reach 4.5 to 1 on the default light background? An answer is a ratio per sampled terminal.",
    "consumed_by": "legend",
}


def brief_plan(cli) -> Path:
    app = cli.repository("term-app")
    lib = cli.repository("term-lib")
    cli.git(lib, "commit", "--allow-empty", "-m", "second")
    runbook = cli.open("meter-brief", app)
    cli.ok("tools", {"path": str(lib)}, runbook=runbook)
    sizes = [
        ("repos", "several", "term-app and term-lib"),
        ("sessions", "several", "two sittings"),
        ("isolation", "git worktree per lane", "wt makes each lane's worktree"),
    ]
    calls(
        cli,
        runbook,
        [
            ("record add", {"kind": "size", "question": q, "answer": a, "fact": f})
            for q, a, f in sizes
        ],
    )
    calls(
        cli,
        runbook,
        [
            (
                "record add",
                {
                    "kind": "story",
                    "text": "As a reader of the usage meter, when my terminal uses a light theme, I want the bars in its own colours, so that I can read them.",
                    "done_when": "the bars take the theme's palette",
                    "check": {
                        "command": "bun test src/meter",
                        "result": "0 fail",
                        "false_pass": "a fixed palette in the fixture; the theme fixture closes that",
                    },
                },
            ),
            (
                "record add",
                {
                    "kind": "decision",
                    "text": "Truecolor sits beside the sixteen-colour fallback.",
                    "source": "said",
                    "where": '"keep the fallback"',
                },
            ),
            (
                "record add",
                {"kind": "must-determine", "text": "Does the legend show bright black?"},
            ),
            (
                "record set",
                {
                    "id": "must-determine-1",
                    "status": "answered",
                    "decision": {
                        "text": "The legend shows bright black.",
                        "source": "inferred",
                        "where": "the theme table",
                    },
                },
            ),
            (
                "record add",
                {
                    "kind": "contract",
                    "name": "palette-api",
                    "status": "fixed",
                    "boundary": "palette to legend",
                    "declared_in": "src/meter/palette.ts",
                    "language": "ts",
                    "statement": "export function colourOf(level: number): string",
                    "data": "a level in, a colour name out",
                },
            ),
            (
                "record add",
                {
                    "kind": "contract",
                    "name": "token-type",
                    "status": "open",
                    "boundary": "term-lib to term-app",
                    "declared_in": "src/tokens.ts",
                    "language": "ts",
                    "statement": "export type Token = { level: number }",
                    "data": "a token type",
                    "open_detail": "whether level is bounded; tokens closes it and messages the colours lane",
                },
            ),
            (
                "record add",
                {
                    "kind": "unit",
                    "name": "tokens",
                    "changes": "Add the token type.",
                    "owns": ["src/tokens.ts"],
                    "provides": ["token-type"],
                    "makes_true": "term-lib exports the token type.",
                    "behaviors": ["Token holds a level, shown by bun test src/tokens.test.ts"],
                    "owes": "tests first",
                    "settle": "the test cases",
                    "repository": "term-lib",
                },
            ),
            (
                "record add",
                {
                    "kind": "unit",
                    "name": "meter-colours",
                    "changes": "Give the meter its theme's colours.",
                    "owns": ["src/meter/palette.ts", "src/meter/legend.ts", "src/meter/render.tsx"],
                    "makes_true": "The meter and its legend draw in the theme's colours.",
                    "repository": "term-app",
                },
            ),
            (
                "record add",
                {
                    "kind": "unit",
                    "name": "palette",
                    "parent": "meter-colours",
                    "changes": "Move the colour table into a module of its own.",
                    "owns": ["src/meter/palette.ts", "src/meter/render.tsx#colours"],
                    "provides": ["palette-api"],
                    "consumes": ["token-type"],
                    "makes_true": "The renderer asks the palette for each colour.",
                    "behaviors": [
                        "colourOf gives the theme's blue for level 1, shown by bun test src/meter/palette.test.ts"
                    ],
                    "owes": "tests first",
                    "known_in_advance": "The table's eighth row is bright black.",
                    "settle": "the test cases",
                    "further": [
                        {"label": "order", "text": "Move the table before changing its callers."}
                    ],
                    "repository": "term-app",
                },
            ),
            (
                "record add",
                {
                    "kind": "unit",
                    "name": "legend",
                    "parent": "meter-colours",
                    "changes": "Draw the legend from the palette.",
                    "owns": ["src/meter/legend.ts", "src/meter/render.tsx#legend"],
                    "consumes": ["palette-api"],
                    "waits": [{"unit": "palette", "needs": "colourOf"}],
                    "makes_true": "The legend shows each level's colour.",
                    "behaviors": ["the legend lists eight colours"],
                    "owes": "tests first",
                    "settle": "the test cases",
                    "repository": "term-app",
                },
            ),
        ],
    )
    cli.ok("waves", runbook=runbook)
    calls(
        cli,
        runbook,
        [("worker set", TOKENS_WORKER), ("worker set", COLOURS_WORKER), ("worker set", RESEARCHER)],
    )
    roots = [r["root"] for r in cli.state(runbook)["repositories"]]
    cli.ok(
        "plan set",
        {
            "title": "The usage meter in the terminal's own colours",
            "goal": "The usage meter and its legend draw in the colours the terminal's theme gives each level.",
            "glossary": [{"term": "level", "meaning": "a bar's fill, from 0 to 7"}],
            "early_stops": "No early stop is allowed.",
            "starting_state": "The trunk passes bun test, per the Tooling line.",
            "perspective": "You are the coordinator. You implement nothing.",
            "task": "Run the three waves and the finish.",
            "read_first": [{"document": "/work/term-app/docs/theme.md", "sections": "Palette"}],
            "amendments": ["theme.md, Palette: the legend shows bright black. Source: decision-2."],
            "unchanged_modules": [{"name": "config", "path": "src/config.ts"}],
            "coordinator_agent_type": "runbook:work-coordinator",
            "conventions": ["Every example uses invented names."],
            "messages": [
                {
                    "event": "tokens lands",
                    "from": "you",
                    "to": "colours-worker",
                    "holds": "the landed commit",
                }
            ],
            "escalation_kinds": ["a change to a theme name"],
            "waves": [
                {
                    "wave": 1,
                    "before": "git status --short prints nothing",
                    "create": [],
                    "ends_when": "tokens-worker reports landed",
                },
                {
                    "wave": 2,
                    "before": "the trunk holds tokens",
                    "create": ["wt switch --create colours --base trunk"],
                    "ends_when": "palette lands",
                },
                {
                    "wave": 3,
                    "before": "the trunk holds palette",
                    "create": [],
                    "ends_when": "legend lands",
                },
            ],
            "finish": {
                "on_trunk": "none",
                "simplify": True,
                "suites": [{"command": "bun test", "result": "0 fail"}],
            },
            "tooling": [
                {"command": "bun test", "result": "214 pass, 0 fail", "date": "2026-12-01"}
            ],
            "constraints": "Every commit goes through the hooks.",
            "invitations": "You word your own messages.",
            "suite": {"command": "bun test", "result": "0 fail"},
            "person_checks": [
                {"steps": "open the meter in a light terminal", "result": "every bar reads"}
            ],
            "repositories": [
                {
                    "root": roots[1],
                    "name": "term-lib",
                    "ships": "first, ahead of term-app, for token-type",
                    "reaches": "none",
                    "rules": "none",
                    "checks": [{"command": "bun test", "result": "40 pass", "date": "2026-12-01"}],
                },
                {
                    "root": roots[0],
                    "name": "term-app",
                    "ships": "second",
                    "reaches": "a pinned commit of term-lib",
                    "rules": "none",
                    "checks": [],
                },
            ],
            "sessions": [
                {"name": "first-half", "units": ["tokens"]},
                {"name": "second-half", "units": ["meter-colours"]},
            ],
        },
        runbook=runbook,
    )
    cli.ok(
        "unit note",
        {"unit": "palette", "note": "colourOf clamps a level above 7 to 7."},
        runbook=runbook,
    )
    cli.ok(
        "handoff write",
        {
            "session": "first-half",
            "starts_at": "wave 2",
            "landed": [
                {"sha": "9d3e7aa", "subject": "feat(tokens): add the token type", "base": "4be1c02"}
            ],
            "state": "none",
            "waiting_on": "none",
            "learned": ["Token levels stop at 7, src/tokens.ts:3"],
            "changed": [],
            "open": [],
            "first_step": "runbook status, which reads run running at wave 2",
        },
        runbook=runbook,
    )
    return runbook


CASES = [
    ("lean", "plan.md", "plan-lean.expected"),
    ("lean", "units/palette/unit.md", "unit-without-worker.expected"),
    ("lean", "plan-documents/readiness.md", "readiness.expected"),
    ("brief", "plan.md", "plan-brief.expected"),
    ("brief", "units/tokens/unit.md", "unit-body.expected"),
    ("brief", "units/meter-colours/units/palette/unit.md", "unit-lane-body.expected"),
    ("brief", "units/meter-colours/unit.md", "unit-holding-units.expected"),
    ("brief", "units/meter-colours/units/palette/notes.md", "notes.expected"),
    ("brief", "questions/contrast-reader/question.md", "question.expected"),
    ("brief", "handoffs/first-half.md", "handoff.expected"),
]


@pytest.mark.parametrize(("plan", "relative", "expected"), CASES)
def test_each_rendered_file_matches_its_expectation(
    cli, plan: str, relative: str, expected: str
) -> None:
    runbook = lean_plan(cli) if plan == "lean" else brief_plan(cli)
    actual = normalized(cli, runbook, (runbook / relative).read_text())
    assert actual == (EXPECTED / expected).read_text()


def test_the_coordinator_log_lists_each_stored_event(cli) -> None:
    runbook = cli.open()
    events = [
        {"at": "2026-12-19T14:00:00+00:00", "kind": "run-start", "wave": 1},
        {
            "at": "2026-12-19T14:02:11+00:00",
            "kind": "spawn",
            "worker": "palette-worker",
            "attempt": 1,
        },
    ]
    cli.set_state(runbook, events=events)
    cli.ok("record add", {"kind": "intent", "text": "a write that renders"}, runbook=runbook)
    actual = (runbook / "logs/coordinator-log.md").read_text()
    assert actual == (EXPECTED / "coordinator-log.expected").read_text()
