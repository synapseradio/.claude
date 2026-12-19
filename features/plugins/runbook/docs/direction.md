# Where nested planning is headed

This note records what the runbook plugin designs today for a plan whose parts are planned on their own, what it leaves open, and the cost the next design has to remove. It is for whoever next changes how agents in a nested plan talk to each other. `docs/design/command-line.md` and `docs/design/references.md` hold the design it summarises.

## What exists

- One run book holds a plan at every depth. A part of the plan is a unit that holds units: each held unit is a record whose `parent` names the unit that holds it, and its directory sits at `units/[unit]/units/[unit]/` inside the holding unit's directory, with the same five entries at every depth. `runbook status` lists every unit, and `runbook waves` orders every leaf at every depth into one sequence of waves.
- Every write to a run book goes through the `runbook` script, one JSON object per call. `runbook validate` checks every unit at every depth in one call, `owns_outside_parent` among its codes.
- A planner may start a planning delegate to cut a unit into units. The delegate adds its units with `record add` and `parent` in the same run book and keeps what it prepared with `document put` or `context put`. Planning waits on it through `wait set` with `{"on": "delegate", "note": ...}`. The script records nothing about who cut which unit.
- The plan has one stage, one `publish`, and one `approve`. `plan.md` states the top-level units, and the `unit.md` of each unit that holds units states the units it holds; the published hashes cover both. The session's main agent alone enters plan mode and asks a person.
- One run has one coordinator and one sequence of waves. A worker whose `units` names a unit that holds units holds every leaf under it, and each leaf's landing is recorded with `unit land`.
- Messages travel one level at a time, between an agent and whoever started it:
  - While planning, a planning delegate's question goes to the planner that started it. The planner answers from its confirmed records, decisions, and known records, or sends the question on to whoever started it.
  - While running, a coordinator sends each judgment call to whoever started it: the advisor, the session's main agent, which followed `hand-over.md` and read the run book's documents, with every unit and worker unread. It reads a unit with `runbook unit read` only when a question names it.
  - An answer returns down the same chain, word for word.
- Each reference addresses its roles by relation, "whoever started you" and "each agent you start", so one text serves at every depth.

## The cost to solve

A question that a level cannot answer from what it holds climbs one level at a time, and its answer descends the same way. The planner, and later the advisor, relays for every level beneath it: each relay costs it a turn and context, and each level in between costs a turn too. The deeper the units nest and the more delegates plan them, the more of the top level's context goes to messages it only passes on.

## What is open

- Addressing. A coordinator reaches the session's main conversation as `main`. An agent started by another delegate can address that delegate only where it has a name. The sub-agents docs say a subagent starts with a roster "listing `main` and every other named agent in the session, each a valid `to` value for `SendMessage`", that the roster "appears only when the subagent's tools include `SendMessage` and at least one other agent has a name", and that it "is a snapshot taken when the subagent starts, so agents named later don't appear". They tie a name given at spawn to a session started "with agent teams enabled" (<https://code.claude.com/docs/en/sub-agents.md>, read 2026-12-06). The page does not say whether a message to a named agent is delivered at every depth of nesting, or how an agent learns its own name to hand it to the agents it starts; both stay open.
- Routing past the levels in between. A question from three levels down that only a person can settle should not need a turn from each level above it. Candidates: a question stored in the run book that the top level reads through `status`; a direct message from any agent to the advisor, carrying the run book's path as the return address; or a router agent whose only work is relaying.
- Sideways messages. Two units that share a contract read the same contract record, so a contract has one statement. A change to it during a run takes `run stop`, `reopen`, the change, and a new `publish` and `approve`; a lighter route for telling every consumer is not designed.
- Answering from an unread run book. The advisor starts the coordinator with every unit unread, so its context stays light. A question from a deep unit then costs a read at the moment it arrives. Whether that read should instead belong to the agent that holds the unit is not designed.
- A part closed on its own. The stage is one value for the whole plan, so a part cannot be approved, or closed to writes, while the rest is still planned.

## What must stay true

- Entering plan mode and asking a person stay with the session's main agent.
- The plan changes through `runbook` commands alone, and the text a person approves is a byte-for-byte copy of the rendered `plan.md`.
- A unit's directory has the same layout at every depth, so any routing design can find a unit's files from the run book's path and the unit's name alone.
- Run-book writes go through the `runbook` script alone, so one allow rule covers a run at any depth.
- The plugin states the isolation its workers need as a guarantee and names no mechanism for it.
