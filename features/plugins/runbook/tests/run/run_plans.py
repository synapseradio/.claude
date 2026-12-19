"""Approved plans built through the script's own commands, from `open` to `approve`.

`Plans.session` builds a plan one session works itself: one unit, `palette`.
`Plans.coordinated` builds a plan a coordinator runs: `palette` in wave 1 and
`legend` in wave 2, each held by a worker of its own, both owning
`src/meter/index.ts`, and a researcher, `contrast-reader`, asked in wave 1.
Each walks the passes from align to exit, publishes, and approves.
"""

from pathlib import Path

TOOLING = [{"command": "bun test", "result": "214 pass, 0 fail", "date": "2026-12-19"}]
SUITE = {"command": "bun test", "result": "0 fail"}
STORY = {
    "kind": "story",
    "text": "A reader sees the meter in their terminal's own colours.",
    "done_when": "bun test src/meter/palette.test.ts passes",
    "check": {
        "command": "bun test src/meter/palette.test.ts",
        "result": "0 fail",
        "false_pass": "a snapshot of the old table; the test reads the module",
    },
}
UNIT_FIELDS = {
    "makes_true": "The meter draws in the terminal's own colours.",
    "behaviors": ["a sixteen-colour terminal shows the fallback table, seen in palette.test.ts"],
    "owes": "a test file beside the module",
    "settle": "the names of the colour constants",
    "known_in_advance": "The fallback table keeps bright black at index 8.",
}
SESSION_UNIT = {
    "kind": "unit",
    "name": "palette",
    "changes": "Move the colour table into a module of its own.",
    "owns": ["src/meter/palette.ts"],
    "known_in_advance": "The fallback table keeps bright black at index 8.",
    "edits": [{"path": "src/meter/palette.ts", "symbol": "PALETTE", "change": "new module"}],
    "test_first": "a sixteen-colour terminal gets the fallback table",
    "check": "bun test src/meter/palette.test.ts passes; it catches a missing fallback",
    "commit": "One commit through the hooks.",
}
WORKER = {
    "role": "worker",
    "agent_type": "general-purpose",
    "model": "sonnet",
    "effort": "medium",
    "work": "Builds the meter's colours.",
    "summary": "the meter's colours",
    "checks": {"command": "bun test src/meter", "result": "0 fail"},
    "hook_runs": "biome format, biome lint, tsc",
    "commit_rule": "One commit through the hooks, subject in the imperative.",
}
RESEARCHER = {
    "name": "contrast-reader",
    "role": "researcher",
    "agent_type": "general-purpose",
    "model": "sonnet",
    "effort": "medium",
    "work": "Finds how bright black reads on the default background.",
    "wave": 1,
    "summary": "bright black's contrast",
    "question": "How does bright black read on the default background?",
    "consumed_by": "legend",
}
SESSION_PLAN = {
    "title": "Usage meter palette",
    "goal": "The usage meter draws in the terminal's own sixteen colours.",
    "branch": "meter-palette",
    "tooling": TOOLING,
    "constraints": "Touch only src/meter.",
    "suite": SUITE,
    "contracts_none": "src/meter read in full; no boundary crosses a unit",
}
COORDINATED_PLAN = {
    "title": "Usage meter colours",
    "goal": "The usage meter draws in the terminal's own sixteen colours and in truecolor.",
    "tooling": TOOLING,
    "constraints": "Touch only src/meter.",
    "suite": SUITE,
    "early_stops": "none",
    "starting_state": "the trunk at its tip",
    "perspective": "a terminal user who picked their own theme",
    "task": "Move the colours into a palette module and colour the legend from it.",
    "invitations": "Say where a colour reads wrong.",
    "contracts_none": "src/meter read in full; no boundary crosses a unit",
    "coordinator_agent_type": "work-coordinator",
    "finish": {"on_trunk": "bun test", "simplify": True, "suites": [SUITE]},
    "waves": [
        {"wave": 1, "before": "nothing", "create": [], "ends_when": "palette lands"},
        {"wave": 2, "before": "nothing", "create": [], "ends_when": "legend lands"},
    ],
}
PASSES = ("size", "gather", "settle", "write", "verify", "exit")


class Plans:
    """Calls that build and approve a plan in a fresh run book, each through the script."""

    def __init__(self, cli) -> None:
        self.cli = cli

    def calls(self, runbook: Path, sequence: list[tuple[str, dict]]) -> None:
        for command, data in sequence:
            self.cli.ok(command, data, runbook=runbook)

    def common(self, runbook: Path, sessions: str) -> None:
        self.calls(
            runbook,
            [
                ("record add", {"kind": "intent", "text": "Colours follow the terminal."}),
                (
                    "record set",
                    {
                        "id": "intent-1",
                        "status": "confirmed",
                        "confirmed_by": {"who": "the user", "words": "yes, its own colours"},
                    },
                ),
                ("record add", STORY),
                (
                    "record add",
                    {"kind": "size", "question": "repos", "answer": "one", "fact": "one"},
                ),
                (
                    "record add",
                    {"kind": "size", "question": "sessions", "answer": sessions, "fact": "one"},
                ),
            ],
        )

    def approve(self, runbook: Path) -> Path:
        """Move through every pass to exit, publish, and approve."""
        for to in PASSES:
            self.cli.ok("pass move", {"to": to}, runbook=runbook)
        mode_file = self.cli.home / ".claude/plans/quiet-otter.md"
        mode_file.parent.mkdir(parents=True, exist_ok=True)
        self.cli.ok("publish", {"plan_mode_file": str(mode_file)}, runbook=runbook)
        self.cli.ok("approve", runbook=runbook)
        return runbook

    def session_filled(self, runbook: Path) -> Path:
        self.common(runbook, "one")
        self.calls(runbook, [("record add", SESSION_UNIT), ("plan set", SESSION_PLAN)])
        return runbook

    def coordinated_filled(self, runbook: Path, held: bool = False) -> Path:
        """Fill the coordinated plan; `held` puts both leaves under a unit `meter`."""
        self.common(runbook, "one")
        unit = {"kind": "unit", **UNIT_FIELDS}
        if held:
            self.calls(
                runbook,
                [
                    (
                        "record add",
                        {
                            **unit,
                            "name": "meter",
                            "changes": "Colours the meter.",
                            "owns": [
                                "src/meter/palette.ts",
                                "src/meter/legend.ts",
                                "src/meter/index.ts",
                            ],
                        },
                    )
                ],
            )
            unit["parent"] = "meter"
        self.calls(
            runbook,
            [
                (
                    "record add",
                    {
                        "kind": "size",
                        "question": "isolation",
                        "answer": "one-at-a-time",
                        "fact": "x",
                    },
                ),
                (
                    "record add",
                    {
                        **unit,
                        "name": "palette",
                        "changes": "Builds the palette module.",
                        "owns": ["src/meter/palette.ts", "src/meter/index.ts"],
                    },
                ),
                (
                    "record add",
                    {
                        **unit,
                        "name": "legend",
                        "changes": "Colours the legend from the palette.",
                        "owns": ["src/meter/legend.ts", "src/meter/index.ts"],
                        "waits": [{"unit": "palette", "needs": "the palette module"}],
                    },
                ),
                ("worker set", {**WORKER, "name": "palette-worker", "units": ["palette"]}),
                ("worker set", {**WORKER, "name": "legend-worker", "units": ["legend"]}),
                ("worker set", RESEARCHER),
                ("plan set", COORDINATED_PLAN),
            ],
        )
        self.cli.ok("waves", runbook=runbook)
        return runbook

    def session(self, runbook: Path) -> Path:
        """An approved plan one session works itself."""
        return self.approve(self.session_filled(runbook))

    def coordinated(self, runbook: Path, held: bool = False) -> Path:
        """An approved plan a coordinator runs in two waves."""
        return self.approve(self.coordinated_filled(runbook, held))
