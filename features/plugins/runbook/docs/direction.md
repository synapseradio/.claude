# Where recursive planning is headed

This note records what the runbook plugin designs today for plans nested inside plans, what it leaves open, and the cost the next design has to remove. It is for whoever next changes how agents in a nested plan talk to each other.

## What exists

- A run book is recursive. A subplan's run book has the same layout as its parent's, `state.json` included, and sits under the parent's `subplans/` directory, as far down as the spawning tool's depth limit allows. `runbook init --parent` creates one and records it in the parent's state, `runbook return` hands it back, and `runbook status` reports the whole tree. In the parent's state a subplan is its subplan record plus one unit record of the same name, which `runbook waves` places like any unit.
- Every read and write of a run book, at every depth, goes through the `runbook` CLI. `runbook lint` on a parent runs each subplan's own lint with it.
- A planner that another agent started hands its run book back and never enters plan mode. The session's main agent enters plan mode once, after every subplan is back and no delegate it started is running, and publishes its own plan alone. That plan states each subplan's goal, owner, edge contracts, and run-book path.
- A wave may name a subplan as its work. The subplan is run by a coordinator of its own where `runbook status` on its run book reports `worked_by` as `coordinator`, or by one agent where it reports `session`, started by the coordinator of the plan above it.
- Messages travel one level at a time, between an agent and whoever started it:
  - While planning, a subplanner's question goes to its parent planner. The parent answers from its confirmed lines, decisions, and known lines, or sends the question on to whoever started it. Only the session's main agent asks a person.
  - While running, a coordinator sends each judgment call to whoever started it. Under the root plan that is the advisor, the session's main agent, which has read what `runbook handover` printed: the planning records in summary, each design artifact, and the path of every file in the tree. It opens a worker file or a subplan only when a question names it, and hands a question that names two or more files to a delegate. Under a subplan it is the coordinator one level up, which answers from its own plan's text or sends the question on.
  - An answer returns down the same chain, word for word.
- Each plan addresses its roles by relation, "whoever started you" and "each agent you start", so one text serves at every depth.

## The cost to solve

Every question that a level cannot answer from its own plan climbs one level at a time, and its answer descends the same way. A root planner, and later the advisor, is therefore tied up relaying for every level beneath it: each relay costs it a turn and context, each level in between costs a turn too, and a coordinator in the middle, which was built only to orchestrate, has to decide whether its own plan's text answers a question from below. The deeper the tree and the more questions per subplan, the more of the root's context goes to messages that it only passes on.

## What is open

- Addressing. A coordinator reaches the session's main conversation as `main`. An agent started by another delegate can address that delegate only where it has a name. The sub-agents docs say a subagent starts with a roster "listing `main` and every other named agent in the session, each a valid `to` value for `SendMessage`", that the roster "appears only when the subagent's tools include `SendMessage` and at least one other agent has a name", and that it "is a snapshot taken when the subagent starts, so agents named later don't appear". They tie a name given at spawn to a session started "with agent teams enabled" (<https://code.claude.com/docs/en/sub-agents.md>, read 2026-12-06). The page does not say whether a message to a named agent is delivered at every depth of nesting, or how an agent learns its own name to hand it to the agents it starts; both stay open. The coordinator's fallback, returning a report that opens on its questions and being resumed with the answers, works at any depth but stops the subplan while it waits.
- Routing past the levels in between. A question from three levels down that only a person can settle should not need a turn from each level above it. Candidates: an inbox file per run book, such as `logs/questions.md`, that the root reads through `status`; a direct message from any agent to the advisor, carrying its run book's path as the return address; or a router agent whose only work is relaying.
- Sideways messages. Two subplans that share a contract learn of an amendment only through the plan above both. A way for the owner of a contract to tell every consumer, wherever each sits in the tree, is not designed.
- Answering from an unread tree. The advisor starts the coordinator holding the hand-over's summary and path list, with every worker file and subplan unopened, so its context stays light. A question from deep in the tree then costs a read at the moment it arrives, by the advisor or by a delegate it starts. Whether that read should instead belong to the level that holds the file is not designed.
- Changes after approval. A person approves the root plan. What a change inside a subplan needs once the run is under way, and whether it reaches a person, is decided today case by case through the judgment calls that climb.
- Approval of a subplan on its own. A subplan is approved only as part of the root. A planner that wants a person's word on one subplan before the rest is planned has no route for it beyond a question that climbs.

## What must stay true

- Entering plan mode and asking a person stay with the session's main agent.
- A plan is changed in its own `plan.md` and nowhere else, and the text a person approves is a byte-for-byte copy of the root plan.
- A run book's layout is the same at every depth, so any routing design can find a plan's files from its run book's path alone.
- Run-book files are reached through the `runbook` CLI alone, so one allow rule covers a run at any depth.
- The plugin states the isolation its workers need as a guarantee and names no mechanism for it.
