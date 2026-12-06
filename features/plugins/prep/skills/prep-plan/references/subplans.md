# Subplans

Read this when the size pass answers a subplan for a part of the work. A subplan is a plan for one part, an aspect, a wave, a phase, or an initiative, written by a planner you start. Its run book has the same layout as yours and nests inside yours, under `subplans/`. The plan above it states only its edge: its goal, its owner, the contracts it provides and consumes, and its run book's path.

One approval covers the whole. The session's main agent alone enters plan mode, once every subplan is back, and publishes its own `plan.md` alone. A planner that another agent started hands its run book back, by the first arm of the skill's exit pass.

## Terms

- parent: the plan a subplan is a part of, and the planner that writes it
- subplanner: the delegate that writes a subplan, running the `prep-plan` skill under a prompt its parent wrote
- edge: what a subplan and the rest of its parent's plan rely on from each other: its goal, the paths it owns, and each contract it provides or consumes

## Gather

For each part the size pass named, run the loop below. Run the loops of every part whose edge is stated in one message, so the subplanners work at the same time.

### Delegate a subplan

Entered: the size pass answers a subplan for a part, or the skill's loop Delegate a mission meets a mission too large to state as one delegate's work. Skip it, and plan the part as units of your own plan, where you hold no tool that starts agents or the spawning tool's depth limit leaves no room below you.

1. State the part's edge. Write its goal as one sentence, the paths it owns, and a contract line for each contract that crosses its edge, fixed and stated in full. An edge that cannot be stated yet sends the loop to the settle pass with that unknown.
2. Write a subplan line in the readiness file, with its run book "out".
3. Start one planner delegate, in the background, at the pair the blocks of `references/workers.md` give for judgment work. Its prompt holds: the instruction to load `prep:prep-plan` through the Skill tool and plan the part; the goal; the confirmed intent and story lines the part serves, with who confirmed them; each edge contract in full; the owned paths; your run book's absolute path, named as the run book of whoever started it; and the line "Hand your run book back to me when your verify pass ends."
4. Answer what it sends up. An answer your confirmed lines, your decision lines, or your known lines state goes back from them, quoted. Any other question is yours to put to whoever started you, by the align pass's answer guard, and its answer goes back down word for word.
5. On its return, run `uv run --python 3.15 --no-project [the skill's directory]/scripts/runbook.py status --runbook [your run book]`, and find the subplan's object under `subplans`. Read its `plan`, at least the Goal line, the Contracts section, and the Roster. Bring the subplan line up to date with its run book's path and its owner.
6. Compare each edge contract as the subplan states it with your contract line. A difference is an unknown for the settle pass.

Recurses: a subplanner runs this same loop on a part of its own part, with its run book as the parent, to any depth the spawning tool allows.
Ends: each subplan line holds a run book whose `status` object has a `plan`, and no question of its planner's is open.
Next: the step that called it.

Carry on with the rest of your own gather pass while subplanners are out. The exit pass waits for every one of them.

## Write

- Give the plan a Subplans section, one entry per subplan, from the brief template: its goal word for word from its own Goal line, its owner, its edge contracts by name, and its run book's absolute path. State each edge contract in full in your Contracts section, with the subplan as its owner or a consumer.
- Give each subplan one Roster row and one owner, chosen by what `status` reports for the subplan's own run book: `worked_by` "coordinator" takes a coordinator of its own, of the session's coordinator agent type, on sonnet at medium; "session" takes one agent at the pair its plan warrants. Either reports to the coordinator of your plan.
- Name the subplan as the work of a wave. A wave may hold a subplan beside units, and a subplan that waits on a unit sits in a later wave.
- Leave everything inside the subplan to its own run book. Your plan holds no unit, lane, or worker of the subplan.
- Give the subplan's Run line this form: "Run: the agent running `[the parent plan's absolute path]` starts you on this plan and you report to it. From the next line on, "you" is [the coordinator of this plan | the one agent that works this plan]."
- Messages travel one level at a time. A subplan's coordinator sends its judgment calls to the coordinator that started it, which answers from your plan's text or sends the question on to whoever started it. `docs/direction.md` in the plugin holds what this routing leaves open.

## Verify

Back to gather where one fails:

- `runbook.py status` on your run book lists every subplan the plan names, each with a `plan`.
- Each edge contract reads the same in your plan and in the subplan that provides or consumes it.

Back to write where one fails:

- Each Subplans entry holds a goal, an owner, its contracts, and an absolute run-book path, and each owner has a Roster row.
- Your plan states nothing from inside a subplan beyond its entry.
