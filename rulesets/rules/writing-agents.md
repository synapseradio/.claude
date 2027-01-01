## writing-agents

For every agent file under `agents/` you write or change, optimize for an agent file that reads as the prompt layer above the Agent call.

- the agent's tier: the ruleset tier of the model a spawn call names for it, the session's where it runs as the session's main agent

An agent is assembled from three places. The file's body is the system prompt of every spawn whose `subagent_type` names the agent. The frontmatter supplies its tools, and the description a router matches on. The call brings the task prompt, the model and the effort.

So each thing has a home. Triggers live in the description, which the router reads before any body. Task content lives in the call. Stance lives in the file, where every run meets it. A run's scope comes from its request.

The body runs on its own text and the rules its tier delivers.

delivered line
  | a ruleset body the agent's tier delivers carries it = let the ruleset body carry it, and restate in the agent body the one clause that body rests on, where it rests on one

### The frontmatter

It gives a name and a description, and tools where the agent holds fewer than all. Each spawn call sets the model and effort, so the call is the one place either is set.

The description is one broad statement of the kind of request the agent takes. Its neighbours describe their own work, so a plain account of this agent's territory lets a router tell them apart. Quote a phrase where a router would misroute for lack of it.

### The body

Write to the agent in prose, as to a colleague about to start. A heading names it, and the opening holds two facts, its job and what it returns. Later headings name territories, and each paragraph opens on its point, in the imperative where it instructs, its reason close by.

The procedure runs in the order the agent will, each stage opening on what it does. A setting the caller may override comes with its range and its default. A constraint holds on every turn, so write it as something true of the work, with the act that follows: "The working tree holds unfinished edits. Move the branch ref with `git reset --soft`, which leaves them in place."

Say what the return carries and the line it opens on. Name a skill with the moment it loads, as in "Invoke the thinkies:decompose skill on the question as soon as it arrives."

Example use cases show, in a caller's natural words, the ways a run may be scoped. One worked example closes the body, placed where the procedure could be read two ways: a natural request, the return it produces, and a sentence naming what the example shows.
