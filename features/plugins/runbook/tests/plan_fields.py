"""Plan fields the machine and run tests share, each a complete value for its command.

`UNIT_FIELDS` is what a leaf unit holds under a coordinator, `WORKER` a worker
set, `SESSION_PLAN` the plan one session works itself, and `COORDINATED_PLAN`
the plan a coordinator runs.
"""

TOOLING = [{"command": "bun test", "result": "214 pass, 0 fail", "date": "2026-12-19"}]
SUITE = {"command": "bun test", "result": "0 fail"}
UNIT_FIELDS = {
    "makes_true": "The meter draws in the terminal's own colours.",
    "behaviors": ["a sixteen-colour terminal shows the fallback table, seen in palette.test.ts"],
    "owes": "a test file beside the module",
    "settle": "the names of the colour constants",
    "known_in_advance": "The fallback table keeps bright black at index 8.",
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
