# A coordinator and workers

Read this when the size pass answers a coordinator and one worker per unit. The plan then carries the run's structure: who exists, what each owns, when each starts, and what each says to whom. A coordinator carries out a stated run well and designs one poorly, so every structural choice is made during planning, the coordinator's part reads as numbered steps, and every judgment call that still comes up during the run goes to whoever started the coordinator.

The plan now has two kinds of reader. The coordinator reads the plan, which holds what the coordinator and every agent share. Each worker needs its own slice in depth, and that material sits in a run-book file of its own that the coordinator hands over by path and leaves unopened.

## Terms

- coordinator: the executor, an agent started in the background on the approved plan's run book, of the session's coordinator agent type where it has one. It creates what each wave needs, starts the wave's agents, relays messages, answers what the plan's text or a command settles, and runs the finish. It orchestrates only: every judgment call goes by message to whoever started it
- worker: one agent that answers for one unit, or one lane, from its first change to its landing. It spawns agents of its own only for work inside what it owns
- integrator: the worker that owns a file several units would otherwise rewrite, wiring in the modules other workers built through their contracts
- researcher: an agent that reads and reports, settling an unknown the next wave needs while the current wave builds
- advisor: the session's main agent, once it has read the run book and started the coordinator. It answers each judgment call the coordinator sends up and carries to a person each question only a person settles. A spawned agent has no tool that asks a person, so every such question travels up to the advisor. A subplan's coordinator is started by the coordinator of the plan above it, and sends its questions there
- run-book file: one file in the run book, written for one reader
- reader: the one agent or lane a run-book file is written for

The run book holds the plan as `plan.md` and each run-book file beside it, at the path `runbook.py init` printed. The plan states that path in full, so no reader derives it. The run book stays out of every commit, and every worktree reaches it by the same absolute path.

## Gather

- Give every unit exactly one worker. Join into one worker a chain of small units that wait on each other, since a fresh agent per link pays for the same reads again.
- Design each worker's work down to its leaves. Wherever every step of a unit, or of a part of one, can be written now, make it a leaf on haiku: a unit of its own with its steps written out, or a delegate named in its worker's delegates line.
- Choose each worker's model and effort from its finished run-book file, by the blocks below. Choose each agent type from the agents the session offers, by the name the spawning tool takes. Write a must verify line for each agent type you have yet to see in the session's list.
- Find how agents can talk here. Where the session has a tool for messages between running agents, workers message the coordinator directly, and the coordinator messages the advisor and keeps running. Where it has none, every message travels in a final report and the next prompt, and waves are cut so no worker needs an answer mid-run.
- Read the limits of the session's spawning tool: how many agents may run at once, how many layers deep an agent may spawn agents of its own, and what a background agent may run. The main agent, the coordinator, a worker, and a worker's delegate make three layers below the main agent, and each level of subplan adds one. Cut a wave wider than the first limit into two, give a worker delegates only where the second limit leaves room, and give the coordinator each command a worker cannot run.
- For each wave, settle what must be true before it starts and what ends it.
- List every event in one agent's work that changes what another agent does. Each becomes a message.
- Write a story line for the person waiting on the run. It decides what each agent reports, what interrupts that person, and what they find at the end.
- Plan a researcher for each unknown that sits behind work yet to run and that no read settles now, such as which assertion strings a later unit must rewrite. The researcher reads and reports while an earlier wave builds, so the next wave starts on answers. Give it its question, where it writes the answer, and the unit that consumes it.

### The pair for each worker

A pair is one model at one effort level. Write each worker's run-book file first, then choose its pair from the finished file, taking the first arm that fits. A pair the user named for a worker stands as named.

```text
kind of work
  | the file asks for a cause, a choice among approaches, or a verdict = judgment work
  | it asks for code or config whose text it leaves the worker to write = build work
  | everything the result will say or change is in the file or in material it names = stated work
  | otherwise = judgment work

stated work
  | the file asks for one lookup, one command's output, or one spelled-out edit = haiku low
  | the result must carry a quote or a citation for each item, or match a format part by part = haiku high
  | otherwise = haiku medium

build work
  | the file names the files to change and one check to pass = sonnet medium
  | otherwise = opus low

judgment work
  | the file lists the points the verdict is scored on = sonnet high
  | otherwise = opus medium
```

The coordinator's row carries a pair too, and it is always sonnet medium. The coordinator's work is stated work on a long run: the plan gives its steps, and every judgment call goes to whoever started it.

Effort is the one control for how much a worker thinks, so set it in the Roster and write nothing about thinking into the worker's lines.

Once the pair is chosen, bring the file up to the row for its model.

| worker's model | its run-book file states | the worker settles |
| --- | --- | --- |
| haiku | every step in order, every path, the exact change, the command to run and the output to return | nothing beyond the steps |
| sonnet | the behaviors with their checks, the contracts by name, the owned paths, the kinds of output owed, the facts known in advance | test cases, internals, order of work, the edge cases the contracts imply |
| opus or fable | the problem, the constraints, the contracts at its edge, the decisions made, the check that shows it done, and which parts warrant delegates of its own | the approach, the design inside its boundary, and everything the sonnet row lists |

A unit that needs more than its row to be buildable is cut wrong: fix a missing contract or split the unit. Give a unit to haiku only where every step can be written now.

### Sort the material

Sort each piece of material by the first arm that fits.

```text
place material
  | the coordinator acts on it: what it creates, whom it starts and when, what
    it relays, what ends a wave, the finish, what it asks about
      = the plan
  | two or more agents rely on it: a contract between units, a shared
    convention, the roster
      = the plan
  | the plan's approval rests on it: the stories, the decisions, the module
    map, who owns which paths
      = the plan
  | exactly one agent or lane acts on it
      = that reader's run-book file
```

The last arm holds a lane's provisioning, checks, and the acts it leaves undone; a unit's behaviors and the facts known in advance; a piece of code or a fixture one unit starts from; the full statement of a contract only one unit meets; a researcher's question; and a worker's own notes as it goes.

Name each file for its reader, and write a file line for it in the readiness file:

- `lane-[branch].md` for a lane
- `unit-[unit name].md` for a worker's unit where the plan has no lanes
- `agent-[roster name].md` for a researcher, or any agent whose work is no unit

## Write

Fill the plan template's Coordination section. It holds these parts.

### Roster

One row per agent: its name, role, its work in one plain sentence, agent type, model and effort, the unit or lane it owns, the wave it starts in, who it reports to, and its run-book file's absolute path. The coordinator copies this roster into every prompt, so each agent knows who else is running and what they own.

### Prompts

The coordinator composes no work. Each prompt it sends holds a greeting naming the agent's role, the work sentence of its Roster row, the plan's Glossary lines for the terms it uses, the Roster in a `<roster>` tag, Shared conventions in a `<conventions>` tag, the values that fill the agent's placeholders, and one line sending the agent to its run-book file by absolute path. State this form once in the plan, with the line that the coordinator hands each file over by path, unread.

### Waves

One numbered block per wave, written as the coordinator's steps:

1. the code the wave's units wait on, landed on the trunk, as a command that shows it exists
2. what to create, each with its exact command or the plan entry that directs it
3. which agents to start, all in one message so they run at the same time, each in the background
4. what to do while they run: wait for reports, and act only on the Messages table
5. what ends the wave: every worker reported landed, with a check between waves only where the user asked for one

Researchers for the next wave start in step 3 of the current one.

### Messages

A table with a row per event: the event, who sends, who receives, and what the message holds. Every plan with workers carries at least these rows:

| event | from | to | holds |
| --- | --- | --- | --- |
| a unit lands | its worker | coordinator | the commit's SHA and subject, and each contract it implemented exactly as stated |
| a unit a worker waits on lands | coordinator | the waiting worker | the SHA, and the order to rebase or start |
| a worker finds a contract wrong | that worker | coordinator | the contract's name, the conflict, the change it proposes; that part of its work stops |
| a contract is amended | coordinator | every worker providing or consuming it | the amended statement, quoted from the plan |
| a worker is blocked | that worker | coordinator | one question, with the options it would choose among |
| a researcher finishes | the researcher | coordinator | the answer, the file it wrote it to, the unit that consumes it |
| a worker's question is a judgment call | coordinator | whoever started the coordinator | the question as the worker put it, the lane it came from, and which lanes wait on it |
| the answer arrives | whoever started the coordinator | coordinator | the answer; the coordinator relays it to the worker word for word |

Give every final report one shape, so the coordinator reads each the same way: a first line of `landed [SHA] [subject]` or `blocked: [question]`, then what changed, then anything the next wave must know.

### Shared conventions

Anything two or more agents each state or rely on, such as a naming scheme, an id format, or a commit message form, goes here once, and into every prompt in the same words.

### Escalation

State what the coordinator does with a question, by kind. It keeps only the first kind and the wording of its own messages.

- a question the plan's text answers, or one a command or a read settles: the coordinator quotes the line, or has it run or read, and answers
- every judgment call, a choice among approaches, any change to a contract, to who owns a file, or to the order of waves, and a question about what an outcome means included: the coordinator stops the affected workers only, keeps every other worker running, and sends the question to whoever started it, by message
- dropping or changing a target outcome, a deletion, a push, or anything published that the plan's text does not hold word for word: the same message, marked as a person's to settle

A question inside one unit's owned paths, where a check catches a wrong answer, never reaches the coordinator: the unit's run-book file gives it to the worker in its "yours to settle" line.

### The coordinator's steps

- Give every step one actor and one end someone can observe.
- Give exact commands and exact names. "Create the worktrees" becomes a line per lane naming its branch and base.
- Settle sizes, splits, and orders in the plan. A step that begins "decide whether" belongs in planning.
- Say what to do on each kind of report: landed, blocked, contract conflict, failed check.
- Say what the coordinator leaves to others: implementing, edits inside a worker's files, and the content of every run-book file. It waits for reports in place of polling.
- Put everything the coordinator would only pass along in a run-book file.

### Contracts and unit entries

- A contract only one unit meets, such as a boundary with code the plan leaves alone, gets one line in the Contracts section, its name and what stays, and its full statement in that unit's run-book file.
- In the plan, give each lane or unit one entry that ends in its run-book file's absolute path.

### Run-book files

Write one file per worker and researcher from the run-book file template.

- Write each unit to the row the table above gives for its worker's model.
- Write the file so its reader can start holding it, the plan sections its header names, and its prompt, with nothing else.
- Cite each contract the plan holds by name, and restate none of them, so an amended contract changes one file.
- Leave each value only the run can supply as an angle-bracketed placeholder, such as `<worktree>`, and name in the plan the step that fills it.
- Write the files before the plan's approval is asked for, so each path in the plan opens. `runbook.py init` creates each with its header, as the skill's loop Open the run book directs, and the write pass fills it.

## Verify

Back to gather where one fails:

- Every unit has exactly one worker.
- Every agent type the Roster names appears in the session's list of agents.

Back to write where one fails:

- Every line of the plan is one the coordinator acts on, two or more agents rely on, or the approval rests on.
- Every Roster agent other than the coordinator has exactly one run-book file, and the plan gives its absolute path.
- Every run-book file opens with its header, names one reader, restates no contract the plan holds, and closes with `## Notes`.
- Every Roster row's work sentence tells a reader holding only it and the Glossary what the agent builds, changes, or finds out.
- Every wave states its start condition, its spawns, and its end.
- Every event that changes another agent's work has a row in the Messages table.
- The coordinator's steps hold no implementation work and need no fact that only a run-book file holds.
- No unit given to sonnet, opus, or fable lists test cases or steps.
- Every Roster row names a model and an effort, and the coordinator's row names sonnet and medium.
- The Escalation part leaves the coordinator no judgment call.
- `runbook.py status --runbook [the run book]` lists one worker file per Roster agent other than the coordinator, and reports `worked_by` as `coordinator`.
