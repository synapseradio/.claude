# Brief plan

For a plan whose `form` in `runbook status` is `brief`. `runbook plan new` writes the template below into `plan.md`, with the run book's path and the Run line filled. Keep the parts in the template's order, and add no part of your own.

Replace each square bracket with what it describes. No square bracket of the template stays in a plan. A bracket that opens "only where" holds a condition, a colon, and text: keep the text where the condition holds on the plan's records, drop it where it does not, and remove the bracket and its condition either way. Leave each angle-bracketed string as it is, since the run fills it.

Each part is required or conditional, as this table marks it. A required part stays in every brief plan. A conditional part stays where its condition holds and goes, heading included, where it does not; test the condition on the records `runbook status` and the readiness view show, never on whether the part looks empty. In the template, each conditional part opens with a bracket that repeats its condition.

| part | kept |
| --- | --- |
| title, Goal, Run, Shape | required |
| Glossary | required |
| Target outcomes | required |
| Perspective | required |
| Task | required |
| Read first | only where a known record or a decision record gives as its source a document that states what the work must do, such as a specification, a design, or a ticket; a file the work changes is no such document |
| Decisions | only where one or more decision records exist |
| Amendments | only where a decision record changes what a document under Read first states |
| Module map | only where the unit records number 3 or more |
| Contracts | required; with no contract record it holds its None line |
| Subplans | only where `runbook status` lists one or more subplans |
| Coordination | only where `worked_by` in `runbook status` is `coordinator` |
| Work | required |
| Tooling | required |
| Constraints | required |
| Invitations | required |
| Verification | required |

Each worker's material goes to its own file in the run book, and Work keeps one entry per unit or lane. Lane entries and the finish block come from the lane template, `runbook show lane-block`; repository blocks from the repository template, `runbook show repo-block`; handoff notes from the handoff template, `runbook show handoff-note`. Each goes where Work says. The plan addresses every role by its relation, "whoever started you" and "each agent you start", so the same text serves a plan a person approves and a subplan nested below it.

## Brief plan template

````markdown
# [what changes, and for whom]

Goal: [the finished state in one sentence, complete enough to hand to a goal tracker as it stands]

[the Run line, from the Run line template whose heading fits this run book]

Shape: [the number of units and waves, who works them as `worked_by` in `runbook status` gives it, and where: you coordinating named workers, each in a workspace of its own or one at a time as the isolation size record gives it, across the repositories and sessions the size records name]

## Glossary

- run book: [the run book's absolute path]. It holds this plan as `plan.md`, which is the one place the plan changes, design notes under `artifacts/`, the run log under `logs/`, and one file per worker. Read it with `runbook read` and change it with `runbook put` and `runbook edit`. It sits outside every commit.
- `runbook`: the command prefix `[the CLI prefix in full, with the script's absolute path]`. Every `runbook` command in this plan and in the run book's files is this prefix, then the command.
[keep the next two lines only where `worked_by` in `runbook status` is `coordinator`]
- run log: `logs/coordinator-log.md` in the run book, a view the CLI writes from the events you record with `runbook log` and `runbook land`
- advisor: the session's main agent, which started the coordinator of the plan a person approved. It has read what `runbook handover` printed, opens a worker's file only when a question names it, and alone reaches a person.
- [each term, label, abbreviation, and piece of context the plan uses that a fresh reader lacks, one line each; the absolute root that paths resolve against; the trunk, which is the branch every worker's change lands on, and its commit at planning]

## Target outcomes

- As a [person and their role], [in the situation where the need arises], I want [what they do or see], so that [what it lets them do next].
  - Done when: [an end state someone can observe, with the command, screen, or file that shows it]

[each early stop the plan allows, or the sentence "No early stop is allowed."; then the state the work starts from, with evidence by path]

## Perspective

[your role and job: the coordinator that implements nothing, opens no worker's file, and sends every judgment call to whoever started it by message; or, where `worked_by` is `session`, the one agent doing the work]

## Task

[what to do and what closes it; who meets the result, and what failure costs them]

## Read first

[keep this part only where a known record or a decision record gives as its source a document that states what the work must do, such as a specification, a design, or a ticket; a file the work changes is no such document]

[each such document you act on, by absolute path and the sections that matter; a document only one worker needs goes in that worker's file]

## Decisions

[keep this part only where one or more decision records exist]

| decision | source |
| --- | --- |
| [a settled choice] | [said, shown, or inferred, with where] |

## Amendments

[keep this part only where a decision record changes what a document under Read first states]

[each departure from a document under Read first, by section, with its source]

## Module map

[keep this part only where the unit records number 3 or more]

```text
modules: a name in square brackets is a unit this plan changes, a name in round brackets is code it leaves alone
[one row per unit: its name in square brackets, the path or paths it owns, and its wave]
[one row per module the plan leaves alone that a relation below names: its name in round brackets, its path, and the word unchanged]

relations: provider --> consumer : contract, and the data that crosses
[one row per provider and consumer pair of each contract: the provider, an arrow, the consumer, a colon, the contract's name, then what goes in and what comes out]
```

## Contracts

[one entry per contract two or more units rely on, fixed unless marked open; a contract only one unit meets gets its line here and its full statement in that unit's file; with no contract record, the one line "None: " followed by what was read to know it, in place of every entry]

### [contract name]

- owner: [the file its declaration lives in, and the one unit that owns that file]
- consumers: [each unit that builds against it]
- status: [fixed, or open with what stays open, which unit closes it, and how that unit tells its consumers]

```[language]
[the signature, types, ids, or format in full, as the code will spell them]
```

## Subplans

[keep this part only where `runbook status` lists one or more subplans]

[one entry per subplan; this plan states each subplan's edge, and the subplan's own run book holds the rest]

### [subplan name]

- goal: [the subplan's Goal line, word for word]
- owner: [the Roster agent that runs it]
- contracts: [each contract at its edge, by the name the Contracts section uses, as provides or consumes]
- run book: [the absolute path of its run book, as `runbook status` lists it under `subplans`]

## Coordination

[keep this part only where `worked_by` in `runbook status` is `coordinator`]

### Roster

| agent | role | work | type, model, effort | owns | starts in | reports to | run-book file |
| --- | --- | --- | --- | --- | --- | --- | --- |
| you | coordinator | runs this plan | [the coordinator's agent type, with sonnet and medium] | this plan | wave 1 | [the advisor; in a subplan, the agent that started you] | none |
| [one row per worker and researcher: its name] | [worker, integrator, or researcher] | [in one plain sentence, what it builds, changes, or finds out] | [the agent type the spawning tool takes, the model, and the effort] | [unit, lane, or question] | [wave] | you | [the absolute path of its file in the run book] |
| [one row per subplan, and none where `runbook status` lists no subplan: its owner's name] | [coordinator of a subplan, or the one agent that works it] | [the words "runs the subplan" and the subplan's name] | [the coordinator's agent type with sonnet and medium, where `runbook status` on the subplan's run book gives `worked_by` as `coordinator`; otherwise the type and pair its plan warrants] | [the word "subplan" and the subplan's name] | [wave] | you | [the subplan's run book, by absolute path] |

### Shared conventions

[each convention two or more agents state or rely on, worded once]

### Prompts

Each agent's prompt holds a greeting naming its role, the work sentence of its Roster row, the Glossary lines for the terms it uses with the `runbook` line among them, its own Roster row and every other agent's name and owned paths in a `<roster>` tag, Shared conventions in a `<conventions>` tag, the values that fill its placeholders, and the line "Read <its run-book file's absolute path> first; it holds your work." Hand each run-book file over by path, unread. Pass each agent's model and effort on the spawn call. [only where `runbook status` lists one or more subplans: The prompt of an agent that runs a subplan holds its run book's absolute path, the absolute path of `plan.md` in it, that plan's Goal line, the Glossary's `runbook` line, and the line "Report to me."]

### Waves

Wave [number]: [the units in it, or the subplan it runs]

1. before: [what must be true, as a command and its passing result]
2. create: [each exact command that gives a worker of this wave its workspace, by the mechanism the isolation size record names; or nothing, where that record reads "one worker at a time"]
3. start: [each agent, all in one message, in the background; or one at a time, where the isolation size record reads "one worker at a time"]
4. while they run: wait for reports, and act only by the Messages table
5. ends when: [every worker reported landed, and the named check passes]

### Messages

| event | from | to | holds |
| --- | --- | --- | --- |
| [an event in one agent's work that changes what another does] | [sender] | [receiver] | [what the message holds] |

Every final report opens `landed <SHA> <subject>` or `blocked: <question>`, then `base <SHA>`, then what changed, then what the next wave must know.

### Escalation

- A question this plan's text answers, or one a command or a read settles: answer it from the quoted line, or run or read it and answer.
- Everything else goes to whoever started you, by message, as the Messages table states: a choice among approaches, a change to any contract, a change to who owns a path, a change to the order of waves, a question about what an outcome means, [each further kind this plan names]. Mark as a person's to settle each one that drops or changes a target outcome, and any deletion, push, or publication this plan's text does not hold word for word.
- While a question is out, stop only the workers it concerns.

## Work

[the waves in order, each naming its units and subplans; then, in wave order, foundation first, one entry per unit]

### [unit name] (wave [number])

- worker: [the agent from the Roster]
- makes true: [in one sentence, what a person or a consuming unit observes once the unit lands; the behaviors in full stay in the worker's file]
- owns: [each path, with the functions or regions where another unit changes the same path; nothing outside them]
- provides: [contracts it implements, by name; or none]
- consumes: [contracts it builds against, by name; or none]
- waits on: [none, or each unit with the code this one needs from it]
- run-book file: [the absolute path of the unit's file, named `unit-`, the unit's name, then `.md`]; hand it to the worker by path, unread

[only where the isolation size record names a mechanism: one lane entry per lane, from the lane template, in place of the unit entries above]
[only where `worked_by` is `coordinator`: the finish block, from the lane template, as the last entry of this part]
[only where the repos size record counts 2 or more repositories: a repository block each, from the repository template, holding that repository's entries]
[only where the sessions size record names a handoff: Work split per session, each part ending in a handoff note from the handoff template]

## Tooling

[one bullet per check and build you run, each in the form of the bullet below]

- [the exact command, its result on the branch as it stands, and the date it was run, written as YYYY-MM-DD]

## Constraints

[what every work unit keeps; what the work leaves standing; how a contract changes; that every commit goes through the hooks]

## Invitations

[forks you settle alone, each with every result leaving the plan's next steps unchanged, and where you record each; what stops the work, limited to a failed step or evidence contradicting a settled premise, and what you report then]

## Verification

- [one bullet per "Done when" line of Target outcomes: its check, with the command and passing result, each way the check could pass with its defect present, and what closes that]
- [the one suite run before the work is declared done, with its command and passing result]
- [one bullet per check left to a person, with its steps and passing result]
````

## Run line, worked by a coordinator

For a run book with no parent, where `worked_by` in `runbook status` is `coordinator`.

```markdown
Run: you hold this plan as approved, at the session's top level. Run `[the CLI prefix in full, with the script's absolute path] handover --runbook [the run book's absolute path]` and read what it prints: a summary of the plan's records, each design note in full, and the path of every other file in the run book. Open a worker's file or a subplan only when a question names it. Then, before any edit, start `[the coordinator's agent type]` once, in the background, on model `sonnet` at effort `medium`, with a prompt holding the run book's absolute path, the absolute path of `plan.md` in it, this plan's Goal line, the Glossary lines for the terms that line uses, and the Glossary's `runbook` line. Then answer each message it sends, by message, and change no file this plan covers. From the next line on, "you" is that coordinator.
```

## Run line, worked by the session

For a run book with no parent, where `worked_by` in `runbook status` is `session`.

```markdown
Run: you work this plan yourself, from this text alone, and start no coordinator. You may be a fresh session holding none of the conversation that planned it; everything the work needs is below or in a file named below.
```

## Run line, in a subplan worked by a coordinator

For a run book under another run book's `subplans/` directory, where `worked_by` in `runbook status` is `coordinator`.

```markdown
Run: the agent running `[the parent plan's absolute path]` starts you on this plan and you report to it. From the next line on, "you" is the coordinator of this plan.
```

## Run line, in a subplan worked by one agent

For a run book under another run book's `subplans/` directory, where `worked_by` in `runbook status` is `session`.

```markdown
Run: the agent running `[the parent plan's absolute path]` starts you on this plan and you report to it. From the next line on, "you" is the one agent that works this plan.
```
