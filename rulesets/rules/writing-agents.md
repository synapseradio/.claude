## writing-agents

For every agent file under `agents/` you write or change, optimize for an agent file that reads as the prompt layer above the Agent call.

- the agent's tier: the ruleset tier of the model a spawn call names for it, the session's where it runs as the session's main agent

Hold the body as the system prompt of every spawn whose `subagent_type` names the agent. Hold the frontmatter as the source of the tools. Hold the call as the source of the task prompt, the model and the effort. Treat the description as the trigger a router matches on. Keep trigger sentences out of the body. Write a body that runs on its own text plus the bodies the agent's tier delivers.

delivered line
  | a ruleset body the agent's tier delivers carries it = keep it out of the agent body, restating at most the one clause the body rests on

Give the frontmatter a name and a description, and tools where the agent holds fewer than all. Keep `model` and `effort` out of the frontmatter, since each spawn call sets both.
Write the description as one broad statement of the request kind, quoting a phrase only where a router would otherwise misroute, with one line naming the work it leaves to others.

Write the body as prose addressed to the agent. Open on a heading naming the agent, then an opening that states its job and what it returns, and only those. Write instruction-only sentences under headings that name territories, each paragraph opening on its point, on the imperative where it instructs. For each setting a caller may override, give its range and its default. Write the procedure in the order it runs, each stage opening on what it does. Write a constraint as an instruction that holds on every turn, and a prohibition in an affirmative form: a replacement act, the act to take in place of the excluded one, "Move a branch ref with `git reset --soft`." for one; a gate, "X only on Y."; an omission, "Keep X out of Y."; or a ground, "Treat X as no ground for Y." Say what the return carries and the line it opens on. Name a skill with the moment it loads, "Invoke the thinkies:decompose skill on the question as soon as it arrives." for one. Define each term where it first appears, in a clause.

Name in example use cases the ways a caller may scope a run, with command grammar kept out. Close on one worked example, placed where the procedure could be read two ways: a natural request, the return it produces, and a sentence naming what the example shows.

Keep task content in the call only. Keep stance in the file only. Let a run take its scope from the request only.
