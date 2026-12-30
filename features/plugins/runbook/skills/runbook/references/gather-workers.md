# Gather: workers

Read in the gather pass where `status` gives `worked_by` as `coordinator`.

For every plan a coordinator runs, optimize for a run whose every structural choice was made during planning.

## Terms

- coordinator: the executor of such a plan, an agent started in the background on the approved plan's run book. It creates what each wave needs, starts the wave's agents, relays messages, answers what the plan's data or a command settles, records each landing, and runs the finish. Every judgment call goes by message to whoever started it
- worker: one agent that answers for the units it holds, from its first change to their landing. It spawns agents of its own only for work inside what it owns. A worker works a unit of the plan or answers a question for the run; a delegate you start while planning is neither
- integrator: the worker that owns a file several units would otherwise rewrite, wiring in the modules other workers built through their contracts
- researcher: an agent that reads and reports, settling an unknown the next wave needs while the current wave builds
- advisor: the session's main agent, once it has started the coordinator. It answers each judgment call the coordinator sends up, and carries to a person each question only a person settles, since a spawned agent has no tool that asks a person
- reader: the one agent a stored worker is written for
- hand-off: work one agent gives another and takes a result back from, such as a unit, a researcher's question, a delegate's part, or a delegated read
- landing record: what the run book keeps for each landed unit: the unit, its worker, the base SHA, the landed SHA, the range between them, and the command that shows the change, with a branch and a rebase outcome only where the setup gives them

## Rules

- Give every unit that holds no unit exactly one worker, and every worker one unit or one unit that holds units. Two units share a worker only where they rewrite the same function or region, which shows as the same entry in the `owns` of both unit records; that worker takes them in the order they rewrite it. Units of two topics keep two workers, whether or not one waits on the other.
- Write a step list for a part of a unit only where every step names a path and an exact change. Give each such part to a delegate, named among its worker's delegates, with its model and effort chosen by `choosing-models.md` in the directory this file is in. A part with a step you cannot write that way stays with the worker.
- Choose each agent type from the agents the session offers, by the name the spawning tool takes. Add a must-verify record for each agent type absent from the session's list of agents.
- Find how agents can talk here. Where your tool list holds a tool for messages between running agents, workers message the coordinator directly, and the coordinator messages the advisor and keeps running. Where it holds none, every message travels in a final report and the next agent's prompt, and waves are cut so no worker needs an answer mid-run.
- Take the spawning tool's limits from its description in your tool list: how many agents may run at once, how many layers deep an agent may spawn agents of its own, and what a background agent may run. The coordinator, a worker, and a worker's delegate make three layers below the main agent. Cut a wave wider than the first limit into two, give a worker delegates only where the second limit leaves room, and give the coordinator each command a worker cannot run. Where the description states no limit, keep the waves as `waves` answers them and state two things in the plan's invitations: a wave the spawning tool refuses in one message starts as many agents as the tool allows and the rest as each one ends, and a worker whose delegate the tool refuses does that part itself.
- For each wave, settle what must be true before it starts and what ends it.
- List every event in one agent's work that changes what another agent does. Each becomes a message.
- For each hand-off whose result a command or a read can check, name the check its receiver runs on the return:
  - a unit's landing: the coordinator records it with `unit land`, which checks that the landed commit is on the trunk
  - a researcher's answer: the unit that consumes it names the command or the read that confirms the answer, run before that unit builds on it
  - a delegate's part: its worker's delegates name the check the worker runs on each return
  - a delegated read: its answer returns with the path and line, or the command, that each finding rests on, and whoever receives the answer opens that line or runs that command before acting on it
- Add a story record for the person waiting on the run, with `record add`. It decides what each agent reports, what interrupts that person, and what they find at the end. It stands beside the stories `story-form.md` counts by topic.
- Plan a researcher for each unknown whose answer needs code a wave of this plan lands and that a later wave builds on, such as which assertion strings a later unit must rewrite. The researcher reads and reports while an earlier wave builds, so the next wave starts on answers. Give it its question and the unit that consumes the answer.

## Sort the material

Sort each piece of material by the first arm that fits.

```text
place material
  | the coordinator acts on it: what it creates, whom it starts and when,
    what it relays, what ends a wave, the finish, what it asks about
      = the plan's fields
  | two or more agents rely on it: a contract between units, a shared
    convention
      = the plan's fields, or a contract record
  | the plan's approval rests on it: the stories, the decisions, who owns
    which paths, one sentence per unit saying what it makes true
      = the records
  | exactly one agent acts on it
      = that reader's stored worker, or the record of the unit it works
```

The last arm holds a worker's provisioning, checks, and the acts it leaves undone; a unit's behaviors and the facts known in advance; a piece of code or a fixture one unit starts from; the full statement of a contract only one unit meets; a researcher's question; and a worker's own notes as it goes.
