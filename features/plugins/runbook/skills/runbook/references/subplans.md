# Subplans

Use this at each size pass, to test whether a part of the work becomes a subplan, and through the passes that follow once one does. A subplan is a plan for one part of the work, written by a planner you start. Its run book has the same layout as yours and nests inside yours, under `subplans/`. One command creates that run book, `runbook init --parent`, and you run it yourself, so the planner you start finds its run book made. The plan above a subplan states only its edge: its goal, its owner, the contracts it provides and consumes, and its run book's path.

One approval covers the whole. The session's main agent alone enters plan mode, once every subplan is back, and publishes its own `plan.md` alone. A planner that another agent started hands its run book back, by the first arm of the skill's exit pass.

## Terms

- parent: the plan a subplan is a part of, and the planner that writes it
- subplanner: the delegate that writes a subplan, running the `runbook` skill under a prompt its parent wrote
- edge: what a subplan and the rest of its parent's plan rely on from each other: its goal, the paths it owns, and each contract it provides or consumes
- part: what one subplan covers: a piece of the work the request names, a group of story lines, or the unit records that serve one story line
- serve: a unit serves the story whose "Done when" its change makes true, and a unit that serves two stories counts toward neither

## The test for a subplan

Take the test at each size pass, and write the subplans size line with the words or the count that decided it.

```text
subplan, for each part the first arm that fits
  | the request's own words name the part as a plan, a phase, or an
    initiative of its own
      = a subplan for that part
  | the run book holds no unit record, and a group of 2 or more story lines
    names no file, module, or contract that a story line outside the group
    names, with 1 or more story lines outside it
      = a subplan for that group of story lines
  | the run book holds unit records, and 4 or more of them serve one
    story line
      = a subplan for those units
  | otherwise
      = one plan
```

The second arm fits only before the first gather pass, on the story lines alone. The third fits only at a size pass entered from gather, on the unit records `runbook status` counts.

## Gather

For each part the test names, run the loop below. Start the subplanners of every such part in one message, so they work at the same time.

### Delegate a subplan

Entered: the test above answers a subplan for a part, or the skill's loop Delegate a mission sends a mission here. Skip it, and keep the part as units of your own plan, where your tool list holds no tool that starts agents or the spawning tool's depth limit leaves no room below you.

1. State the part's edge. Write its goal as one sentence, the paths it owns, and each contract line that crosses its edge, stated in full and reading `fixed`. Take the paths from the `owns` of the part's unit records, or, where it has none yet, from the files and modules its story lines name. An edge that cannot be stated yet, or a contract at it that reads `open`, sends the loop to the settle pass with that unknown.
2. Create its run book yourself, where `runbook status --runbook [your run book]` lists no subplan of the part's name yet. Run `runbook init --parent [your run book's absolute path] --plan-name [a name for the part]`. The command creates the nested run book, records the subplan in your run book as `out`, and prints an object whose `runbook` field is the new run book's absolute path. Where `status` already lists the subplan, take that path from its `runbook` field there.
3. Give the subplan one unit record that stands for it. Where the part has unit records, copy each record's text for the subplanner's prompt, then remove each with `runbook line drop`. Add one unit record with `runbook line add --kind unit`, named exactly as the subplan: its `owns` are the paths the edge gives the subplan, its contracts are the edge contracts, and its `waits` are the units outside the part that it waits on. Then, with `runbook line set`, point each wait that named a removed record at the new record. `runbook waves` places that record like any unit.
4. Start one planner delegate, in the background, on opus at medium effort. Its prompt holds: the instruction to load `runbook:runbook` through the Skill tool and plan the part; the line "Your run book was created for you at [the printed path]; run no `init`."; the goal; the confirmed intent and story lines the part serves, with who confirmed them; each edge contract in full; the owned paths; the unit records you removed, where there were any, as a first cut the subplanner may change; the line "Open no file of the run book above yours; a question about it comes to me."; and the line "Hand your run book back to me when your verify pass ends."
5. Answer what it sends up. An answer your confirmed lines, your decision lines, or your known lines state goes back from them, quoted. Any other question is yours to put to whoever started you, by the align pass's answer guard, and its answer goes back down word for word.
6. On its return, run `runbook status --runbook [your run book]` and find the subplan under `subplans`. Its status reads `returned`, with its goal, its owner, and its contracts' names. Where it still reads `out`, send the subplanner back to hand over by the skill's exit pass, and after two such returns report the subplan to whoever started you.
7. Compare each edge contract as the subplan states it with your contract line. Read the subplan's statement with `runbook read --runbook [your run book] --file subplans/[its name].runbook/plan.md --section Contracts`, and leave the rest of the subplan unopened. A difference is an unknown for the settle pass.

Recurses: a subplanner runs this same loop on a part of its own part, with its run book as the parent, as far down as the spawning tool's depth limit allows.
Ends: `runbook status` shows each subplan as `returned`, and no question of its planner's is open.
Next: the step that called it.

Carry on with the rest of your own gather pass while subplanners are out. The exit pass waits for every one of them.

## Write

- Give the plan a Subplans section, one entry per subplan, from the brief template: its goal word for word from its own Goal line, its owner, its edge contracts by name, and its run book's absolute path. State each edge contract in full in your Contracts section, with the subplan as its owner or a consumer.
- Give each subplan one Roster row and one owner, chosen by what `runbook status --runbook [the subplan's run book]` reports: `worked_by` `coordinator` takes a coordinator of its own, of the session's coordinator agent type, on sonnet at medium; `session` takes one agent at the pair its plan warrants. Either reports to the coordinator of your plan.
- Name the subplan as the work of the wave `runbook waves` gives the unit record that stands for it. A wave may hold a subplan beside units.
- Leave everything inside the subplan to its own run book. Your plan holds no unit, lane, or worker from inside the subplan, and the one unit record that stands for it gets no worker file.
- Give the subplan's Run line this form: "Run: the agent running `[the parent plan's absolute path]` starts you on this plan and you report to it. From the next line on, "you" is [the coordinator of this plan | the one agent that works this plan]."
- Messages travel one level at a time. A subplan's coordinator sends its judgment calls to the coordinator that started it, which answers from your plan's text or sends the question on to whoever started it. `docs/direction.md` in the plugin holds what this routing leaves open.

## Verify

Back to gather where one fails:

- `runbook status --runbook [your run book]` lists every subplan the plan names, each as `returned`.
- Each edge contract reads the same in your plan and in the subplan that provides or consumes it.
- Each subplan has exactly one unit record of its name, and `runbook waves --runbook [your run book]` exits 0, which shows that no wait names a record you removed.

Back to write where one fails:

- Each Subplans entry holds a goal, an owner, its contracts, and an absolute run-book path, and each owner has a Roster row.
- Your plan states nothing from inside a subplan beyond its entry.
- `runbook lint --runbook [your run book]` exits 0, which runs each subplan's own lint with yours.
