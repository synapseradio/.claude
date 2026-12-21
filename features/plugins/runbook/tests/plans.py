"""Two invented plans, as the calls that build them and the calls that carry one to the exit pass.

`SESSION` is a plan one session works itself, with the one unit `palette`.
`COORDINATED` is a plan a coordinator runs: a unit `meter` holding `palette` in
wave 1 and `legend` in wave 2, each with a worker of its own, and a researcher,
`contrast-reader`, whose answer `legend` builds on.
"""

type Calls = list[tuple[str, dict | None]]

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
CONFIRMED = {
    "id": "intent-1",
    "status": "confirmed",
    "confirmed_by": {"who": "the reader", "words": "yes, its own colours"},
}
TOOLING = [{"command": "bun test", "result": "214 pass, 0 fail", "date": "2026-12-01"}]
SUITE = {"command": "bun test", "result": "0 fail"}


def size(question: str, answer: str) -> tuple[str, dict]:
    data = {"kind": "size", "question": question, "answer": answer, "fact": "read in the tree"}
    return "record add", data


def unit(name: str, **fields: object) -> dict:
    """The fewest fields `record add` takes for a unit, and any further ones given."""
    return {
        "kind": "unit",
        "name": name,
        "changes": f"Builds {name}.",
        "owns": [f"src/meter/{name}.ts"],
        **fields,
    }


def worked_unit(name: str, **fields: object) -> dict:
    """A unit holding every field a brief plan asks of a leaf."""
    return unit(
        name,
        **{
            "makes_true": f"The meter shows its {name}.",
            "behaviors": [f"the {name} draws, seen in {name}.test.ts"],
            "owes": "a test file beside the module",
            "settle": "the names of the constants",
            "known_in_advance": "The fallback table keeps bright black at index 8.",
            **fields,
        },
    )


def agent(name: str, role: str, **fields: object) -> dict:
    """The fields every role of worker takes, and any further ones given."""
    return {
        "name": name,
        "role": role,
        "agent_type": "general-purpose",
        "model": "sonnet",
        "effort": "medium",
        "work": f"Carries out what {name} is for.",
        **fields,
    }


def worker(name: str, units: list[str], **fields: object) -> dict:
    """A worker holding every field a plan worked one worker at a time asks of it."""
    return agent(
        name,
        "worker",
        **{
            "units": units,
            "summary": "the meter's colours",
            "checks": {"command": "bun test src/meter", "result": "0 fail"},
            "hook_runs": "a formatter and a linter",
            "commit_rule": "One commit through the hooks.",
            **fields,
        },
    )


RESEARCHER = agent(
    "contrast-reader",
    "researcher",
    wave=1,
    summary="bright black's contrast",
    question="How does bright black read on the default background?",
    consumed_by="legend",
)
SESSION_FIELDS = {
    "title": "Usage meter palette",
    "goal": "The usage meter draws in the terminal's own sixteen colours.",
    "branch": "meter-palette",
    "tooling": TOOLING,
    "constraints": "Touch only src/meter.",
    "suite": SUITE,
    "contracts_none": "src/meter read in full; no boundary crosses a unit",
}
COORDINATED_FIELDS = {
    "title": "Usage meter colours",
    "goal": "The usage meter and its legend draw in the terminal's own colours.",
    "tooling": TOOLING,
    "constraints": "Touch only src/meter.",
    "suite": SUITE,
    "early_stops": "none",
    "starting_state": "the trunk at its tip",
    "perspective": "someone who picked their own terminal theme",
    "task": "Move the colours into a palette module and colour the legend from it.",
    "invitations": "Say where a colour reads wrong.",
    "contracts_none": "src/meter read in full; no boundary crosses a unit",
    "coordinator_agent_type": "work-coordinator",
    "finish": {"on_trunk": "bun test", "simplify": False, "suites": [SUITE]},
    "waves": [
        {"wave": 1, "before": "nothing", "create": [], "ends_when": "palette lands"},
        {"wave": 2, "before": "nothing", "create": [], "ends_when": "legend lands"},
    ],
}
SETTLED: Calls = [
    ("record add", {"kind": "intent", "text": "Colours follow the terminal."}),
    ("record set", CONFIRMED),
    ("record add", STORY),
    size("repos", "one"),
    size("sessions", "one"),
]
SESSION: Calls = [
    *SETTLED,
    (
        "record add",
        unit(
            "palette",
            known_in_advance="The fallback table keeps bright black at index 8.",
            edits=[{"path": "src/meter/palette.ts", "symbol": "PALETTE", "change": "new module"}],
            test_first="a sixteen-colour terminal gets the fallback table",
            check="bun test src/meter/palette.test.ts passes; it catches a missing fallback",
            commit="One commit through the hooks.",
        ),
    ),
    ("plan set", SESSION_FIELDS),
]
COORDINATED: Calls = [
    *SETTLED,
    size("isolation", "one-at-a-time"),
    (
        "record add",
        unit(
            "meter",
            makes_true="The meter and its legend draw in the terminal's colours.",
            owns=["src/meter/palette.ts", "src/meter/legend.ts", "src/meter/index.ts"],
        ),
    ),
    (
        "record add",
        worked_unit("palette", parent="meter", owns=["src/meter/palette.ts", "src/meter/index.ts"]),
    ),
    (
        "record add",
        worked_unit(
            "legend",
            parent="meter",
            owns=["src/meter/legend.ts#rows", "src/meter/index.ts"],
            waits=[{"unit": "palette", "needs": "the palette module"}],
        ),
    ),
    ("worker set", worker("palette-worker", ["palette"])),
    ("worker set", worker("legend-worker", ["legend"])),
    ("worker set", RESEARCHER),
    ("plan set", COORDINATED_FIELDS),
    ("waves", None),
]
TO_EXIT: Calls = [
    ("pass move", {"to": to}) for to in ("size", "gather", "settle", "write", "verify", "exit")
]
