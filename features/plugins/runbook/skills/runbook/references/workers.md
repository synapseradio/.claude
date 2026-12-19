# A coordinator and workers

Use this when `runbook status` reports `worked_by` as `coordinator`: the plan holds two or more units, or one unit and a subplan. The plan then carries the run's structure: who exists, what each owns, when each starts, and what each says to whom. A coordinator carries out a stated run well and designs one poorly, so every structural choice is made during planning, the coordinator's part reads as numbered steps, and every judgment call that still comes up during the run goes to whoever started the coordinator.

The plan now has two kinds of reader. The coordinator reads the plan, which holds what the coordinator and every agent share. Each worker holds its own material alone, in a run-book file of its own. The coordinator hands that file over by path and leaves it unopened, and no other worker opens it.

## Terms

- coordinator: the executor, an agent started in the background on the approved plan's run book, of the session's coordinator agent type where it has one. It creates what each wave needs, starts the wave's agents, relays messages, answers what the plan's text or a command settles, records each landing, and runs the finish. It orchestrates only: every judgment call goes by message to whoever started it
- worker: one agent that answers for one unit from its first change to its landing. It spawns agents of its own only for work inside what it owns
- integrator: the worker that owns a file several units would otherwise rewrite, wiring in the modules other workers built through their contracts
- researcher: an agent that reads and reports, settling an unknown the next wave needs while the current wave builds
- advisor: the session's main agent, once it has started the coordinator. It answers each judgment call the coordinator sends up and carries to a person each question only a person settles. A spawned agent has no tool that asks a person, so every such question travels up to the advisor. A subplan's coordinator is started by the coordinator of the plan above it, and sends its questions there
- run-book file: one file in the run book, written for one reader
- reader: the one agent a run-book file is written for
- hand-off: work one agent gives another and takes a result back from, such as a unit, a researcher's question, a delegate's part, or a delegated read
- landing record: what the run book keeps for each worker's landed change: the worker, the base SHA, the landed SHA, the range between them, and the command that shows the change, with a branch and a rebase outcome only where the setup gives them

The run book holds the plan as `plan.md` and each run-book file beside it, at the path `runbook init` printed. The plan states that path in full, so no reader derives it. The run book stays out of every commit. The planner and the coordinator reach its files through `runbook` commands, and each worker reaches its own file by the absolute path its prompt gives.

## Gather

- Give every unit exactly one worker, and every worker one unit. Two units share a worker only where they rewrite the same function or region, which shows as the same entry in the `owns` of both unit records; that worker takes them in the order they rewrite it. Units of two topics keep two workers, whether or not one waits on the other.
- Write a step list for a part of a unit only where every step names a path and an exact change. Give each such part to a delegate on haiku, named in its worker's delegates line. A part with a step you cannot write that way stays with the worker.
- Choose each agent type from the agents the session offers, by the name the spawning tool takes. Write a must verify line for each agent type absent from the session's list of agents.
- Find how agents can talk here. Where your tool list holds a tool for messages between running agents, workers message the coordinator directly, and the coordinator messages the advisor and keeps running. Where it holds none, every message travels in a final report and the next prompt, and waves are cut so no worker needs an answer mid-run.
- Take the spawning tool's limits from its description in your tool list: how many agents may run at once, how many layers deep an agent may spawn agents of its own, and what a background agent may run. The main agent, the coordinator, a worker, and a worker's delegate make three layers below the main agent, and each level of subplan adds one. Cut a wave wider than the first limit into two, give a worker delegates only where the second limit leaves room, and give the coordinator each command a worker cannot run. Where the description states no limit, keep the waves as `runbook waves` prints them and write two lines into the plan's Invitations: a wave the spawning tool refuses in one message starts as many agents as the tool allows and the rest as each one ends, and a worker whose delegate the tool refuses does that part itself.
- For each wave, settle what must be true before it starts and what ends it.
- List every event in one agent's work that changes what another agent does. Each becomes a message.
- For each hand-off whose result a command or a read can check, name the check its receiver runs on the return, and the line that carries it:
  - a unit's landing: the coordinator records it with `runbook land`, which exits 1 where the landed commit is not on the trunk
  - a researcher's answer: the run-book file of the unit that consumes it names the command or the read that confirms the answer, run before that unit builds on it
  - a delegate's part: its worker's delegates line names the check the worker runs on each return
  - a delegated read: its answer returns with the path and line, or the command, that each finding rests on, and whoever receives the answer opens that line or runs that command before acting on it
- Write a story line for the person waiting on the run. It decides what each agent reports, what interrupts that person, and what they find at the end.
- Plan a researcher for each unknown whose answer needs code a wave of this plan lands and that a later wave builds on, such as which assertion strings a later unit must rewrite. The researcher reads and reports while an earlier wave builds, so the next wave starts on answers. Give it its question, where it writes the answer, and the unit that consumes it.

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
    map, who owns which paths, one line per unit saying what it makes true
      = the plan
  | exactly one agent acts on it
      = that reader's run-book file
```

The last arm holds a worker's provisioning, checks, and the acts it leaves undone; a unit's behaviors and the facts known in advance; a piece of code or a fixture one unit starts from; the full statement of a contract only one unit meets; a researcher's question; and a worker's own notes as it goes.

Name each file for its reader:

- `lane-[unit name].md` for a worker's unit where the isolation size line names a mechanism, named for the first unit where the worker holds two
- `unit-[unit name].md` for a worker's unit otherwise
- `agent-[roster name].md` for an agent that answers a question and changes no file, a researcher for one

## Write

Write the run-book files first, then choose each worker's pair from its finished file, then fill the plan template's Coordination section.

### Run-book files

Write one file per worker and researcher.

- Create each with `runbook file new --runbook [the run book] --name [the file's name] --reader [its Roster name]`, adding one `--unit [unit name]` for each unit the worker holds. The command writes the file's header and the body template for its kind. Fill it with `runbook put`, and change it afterwards with `runbook edit`.
- Write the file so its reader can start holding it, the plan sections its header names, and its prompt, with nothing else.
- Cite each contract the plan holds by name, and restate none of them, so an amended contract changes one file.
- Leave each value only the run can supply as an angle-bracketed placeholder, and name in the plan the step that fills it.
- Write the files before the plan's approval is asked for, so each path in the plan opens.

### The pair for each worker

A pair is one model at one effort level. Choose each worker's pair from its finished run-book file, taking the first arm that fits. A pair the user named for a worker stands as named.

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

### Roster

One row per agent: its name, role, its work in one plain sentence, agent type, model and effort, the unit or lane it owns with its paths, the wave it starts in, who it reports to, and its run-book file's absolute path. The coordinator alone reads the whole table. Into each agent's prompt it copies that agent's own row, and from every other row the name and what that agent owns, so each agent knows who else is running and what they own and holds no other agent's file path.

### Prompts

The coordinator composes no work. Each prompt it sends holds a greeting naming the agent's role, the work sentence of its Roster row, the plan's Glossary lines for the terms it uses, its own Roster row and every other agent's name and owned paths in a `<roster>` tag, Shared conventions in a `<conventions>` tag, the values that fill the agent's placeholders, and one line sending the agent to its own run-book file by absolute path. State this form once in the plan, with two lines beside it: the coordinator hands each file over by path, unread, and a worker opens no other worker's file and sends a question about another worker's material to the coordinator.

### Waves

One numbered block per wave, written as the coordinator's steps:

1. the code the wave's units wait on, landed on the trunk, as a command that shows it exists
2. what to create, each with its exact command or the plan entry that directs it
3. which agents to start, all in one message so they run at the same time, each in the background
4. what to do while they run: wait for reports, and act only on the Messages table
5. what ends the wave: every worker reported landed and each landing stands recorded, with a check between waves only where the user asked for one

Researchers for the next wave start in step 3 of the current one.

### Messages

A table with a row per event: the event, who sends, who receives, and what the message holds. Every plan with workers carries at least these rows:

| event | from | to | holds |
| --- | --- | --- | --- |
| a unit lands | its worker | coordinator | the commit's SHA and subject, the base SHA its change starts from, each contract it implemented exactly as stated, and a branch and a rebase outcome where the setup gives them; the coordinator records it with `runbook land` |
| a unit a worker waits on lands | coordinator | the waiting worker | the SHA, and the order to bring its work up to the trunk or to start |
| a worker finds a contract wrong | that worker | coordinator | the contract's name, the conflict, the change it proposes; that part of its work stops |
| a contract is amended | coordinator | every worker providing or consuming it | the amended statement, quoted from the plan |
| a worker is blocked | that worker | coordinator | one question, with the options it would choose among |
| a researcher finishes | the researcher | coordinator | the answer, the file it wrote it to, the unit that consumes it |
| a worker's question is a judgment call | coordinator | whoever started the coordinator | the question as the worker put it, the worker it came from with its file's path where the question rests on that file, and which workers wait on it |
| the answer arrives | whoever started the coordinator | coordinator | the answer; the coordinator relays it to the worker word for word |

Give every final report one shape, so the coordinator reads each the same way: a first line of `landed [SHA] [subject]` or `blocked: [question]`, then `base [SHA]`, then what changed, then anything the next wave must know.

### Shared conventions

Anything two or more agents each state or rely on, such as a naming scheme, an id format, or a commit message form, goes here once, and into every prompt in the same words.

### Escalation

State what the coordinator does with a question, by kind. It keeps only the first kind and the wording of its own messages.

- a question the plan's text answers, or one a command or a read settles: the coordinator quotes the line, or has it run or read, and answers with the path and line or the command the answer rests on
- every judgment call, a choice among approaches, any change to a contract, to who owns a file, or to the order of waves, and a question about what an outcome means included: the coordinator stops the affected workers only, keeps every other worker running, and sends the question to whoever started it, by message
- dropping or changing a target outcome, a deletion, a push, or anything published that the plan's text does not hold word for word: the same message, marked as a person's to settle

A question inside one unit's owned paths, where a check catches a wrong answer, never reaches the coordinator: the unit's run-book file gives it to the worker in its "yours to settle" line.

### The coordinator's steps

- Give every step one actor and one end someone can observe.
- Give exact commands and exact names. "Set up the workers" becomes a line per worker naming what it starts from and the command that sets it up.
- Settle sizes, splits, and orders in the plan. A step that begins "decide whether" belongs in planning.
- Say what to do on each kind of report: landed, blocked, contract conflict, failed check.
- Say what the coordinator leaves to others: implementing, edits inside a worker's files, and the content of every run-book file. It waits for reports in place of polling.
- Put everything the coordinator would only pass along in a run-book file.

### Contracts and unit entries

- A contract only one unit meets, such as a boundary with code the plan leaves alone, gets one line in the Contracts section, its name and what stays, and its full statement in that unit's run-book file.
- In the plan, give each worker's unit or lane one entry that says in one line what the unit makes true and ends in its run-book file's absolute path.

## Verify

Back to gather where one fails:

- Every unit record stands in exactly one worker's file, and two units share a file only where the same entry stands in the `owns` of both.
- Every agent type the Roster names appears in the session's list of agents.
- Every hand-off whose result a command or a read can check names the check its receiver runs on the return: each landing, each researcher's answer, each delegate's part, and each delegated read.

Back to write where one fails:

- Every line of the plan is one the coordinator acts on, two or more agents rely on, or the approval rests on.
- Every Roster agent other than the coordinator has exactly one run-book file, and the plan gives its absolute path.
- Every run-book file opens with its header, names one reader, restates no contract the plan holds, and closes with `## Notes`.
- Every Roster row's work sentence tells a reader holding only it and the Glossary what the agent builds, changes, or finds out.
- The Prompts part gives each agent its own Roster row, the other agents' names and owned paths, the shared conventions, and its own file's path, and gives it no other agent's file path.
- Every wave states its start condition, its spawns, and its end.
- Every event that changes another agent's work has a row in the Messages table.
- The coordinator's steps hold no implementation work and need no fact that only a run-book file holds.
- No unit given to sonnet, opus, or fable lists test cases or steps.
- Every Roster row names a model and an effort, and the coordinator's row names sonnet and medium.
- The Escalation part leaves the coordinator no judgment call.
- `runbook status --runbook [the run book]` lists one worker file per Roster agent other than the coordinator and reports `worked_by` as `coordinator`, and `runbook lint --runbook [the run book]` exits 0.
