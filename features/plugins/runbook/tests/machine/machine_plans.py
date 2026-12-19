"""Plans built through the script's own commands, for the planning commands' tests.

`Plans.brief` builds a plan a coordinator runs: two leaf units in two waves, held
by one worker, one repository, one session, no contract. `Plans.lean` builds a
plan one session works itself: one unit. Each fills every field `validate`
requires of its form.
"""

from pathlib import Path

from plan_fields import COORDINATED_PLAN as BRIEF_PLAN
from plan_fields import SESSION_PLAN as LEAN_PLAN
from plan_fields import UNIT_FIELDS, WORKER

LEAN_UNIT = {
    "known_in_advance": "The fallback table keeps bright black at index 8.",
    "edits": [{"path": "src/meter/palette.ts", "symbol": "PALETTE", "change": "new module"}],
    "test_first": "a sixteen-colour terminal gets the fallback table",
    "check": "bun test src/meter/palette.test.ts passes; it catches a missing fallback",
    "commit": "One commit through the hooks.",
}


class Plans:
    """Calls that build a plan in a run book, each through the script."""

    def __init__(self, cli) -> None:
        self.cli = cli

    def calls(self, runbook: Path, sequence: list[tuple[str, dict]]) -> None:
        for command, data in sequence:
            self.cli.ok(command, data, runbook=runbook)

    def confirmed_intent(self, runbook: Path) -> None:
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
            ],
        )

    def story(self, runbook: Path) -> None:
        self.cli.ok(
            "record add",
            {
                "kind": "story",
                "text": "A reader sees the meter in their terminal's own colours.",
                "done_when": "bun test src/meter/palette.test.ts passes",
                "check": {
                    "command": "bun test src/meter/palette.test.ts",
                    "result": "0 fail",
                    "false_pass": "a snapshot of the old table; the test reads the module",
                },
            },
            runbook=runbook,
        )

    def sizes(self, runbook: Path, isolation: str | None = "one-at-a-time") -> None:
        sequence = [
            ("record add", {"kind": "size", "question": "repos", "answer": "one", "fact": "one"}),
            (
                "record add",
                {"kind": "size", "question": "sessions", "answer": "one", "fact": "one"},
            ),
        ]
        if isolation is not None:
            sequence.append(
                (
                    "record add",
                    {"kind": "size", "question": "isolation", "answer": isolation, "fact": "x"},
                )
            )
        self.calls(runbook, sequence)

    def unit(self, runbook: Path, name: str, owns: list[str], **fields: object) -> None:
        data = {"kind": "unit", "name": name, "changes": f"Builds {name}.", "owns": owns}
        self.cli.ok("record add", {**data, **UNIT_FIELDS, **fields}, runbook=runbook)

    def worker(self, runbook: Path, name: str, units: list[str], **fields: object) -> None:
        self.cli.ok(
            "worker set", {**WORKER, "name": name, "units": units, **fields}, runbook=runbook
        )

    def brief(self, runbook: Path) -> Path:
        """Fill `runbook` with a plan a coordinator runs, which `validate` passes."""
        self.confirmed_intent(runbook)
        self.story(runbook)
        self.sizes(runbook)
        self.unit(runbook, "palette", ["src/meter/palette.ts"])
        self.unit(
            runbook,
            "legend",
            ["src/meter/legend.ts"],
            waits=[{"unit": "palette", "needs": "the palette module"}],
        )
        self.worker(runbook, "meter-worker", ["palette", "legend"])
        self.cli.ok("plan set", BRIEF_PLAN, runbook=runbook)
        self.cli.ok("waves", runbook=runbook)
        return runbook

    def lean(self, runbook: Path) -> Path:
        """Fill `runbook` with a plan one session works itself, which `validate` passes."""
        self.confirmed_intent(runbook)
        self.story(runbook)
        self.sizes(runbook, isolation=None)
        self.cli.ok(
            "record add",
            {
                "kind": "unit",
                "name": "palette",
                "changes": "Move the colour table into a module of its own.",
                "owns": ["src/meter/palette.ts"],
                **LEAN_UNIT,
            },
            runbook=runbook,
        )
        self.cli.ok("plan set", LEAN_PLAN, runbook=runbook)
        return runbook
