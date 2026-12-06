# Brief plan

For several work units, or one unit worked by more than one agent. Replace each bracket with what it describes, keep the order, and leave out each part that would be empty, heading included. The module map appears only in a heavy plan. Subplans appears only where the size pass answered subplans. Coordination appears only with a coordinator and workers, and then each worker's material goes to its run-book file, with one entry per lane or unit left under Work. Lane entries, repository blocks, and handoff notes come from their own templates and go where Work says. The plan addresses every role by its relation, "whoever started you" and "each agent you start", so the same text serves a plan a person approves and a subplan nested below it.

````markdown
# [what changes, and for whom]

Goal: [the finished state in one sentence, complete enough to hand to a goal tracker as it stands]

Run: [with workers: you hold this plan as approved, at the session's top level. First read every file in the run book, whole: this plan, each run-book file the Roster lists, and each subplan's plan and files, so you can answer what the coordinator sends up. Then start `[the coordinator's agent type]` once, in the background, on model `sonnet` at effort `medium`, with a prompt holding the run book's absolute path, the absolute path of `plan.md` in it, this plan's Goal line, and the Glossary lines for the terms that line uses. Then answer each message it sends, by message, and change no file this plan covers. From the next line on, "you" is that coordinator. | with one agent: you work this plan yourself, from this text alone, and start no coordinator: its run book holds the plan and no worker file. | a subplan: the Run line `references/subplans.md` gives]

Shape: [the number of units and waves, who works them, and where: you alone in this working tree, or you coordinating named workers in lanes, repositories, or sessions]

## Glossary

- run book: [the run book's absolute path]. It holds this plan as `plan.md`, which is the one place the plan changes, working files under `artifacts/`, logs under `logs/`, and one file per worker. It sits outside every commit.
- [with workers] run log: `logs/coordinator-log.md` in the run book, yours to create and append to
- [with workers] advisor: the session's main agent, which started the coordinator of the plan a person approved. It has read every run-book file, and it alone reaches a person.
- [each term, label, abbreviation, and piece of context the plan uses that a fresh reader lacks, one line each; the absolute root that paths resolve against; with lanes, the trunk, the primary checkout, and the trunk commit at planning]

## Target outcomes

- As a [person and their role], [in the situation where the need arises], I want [what they do or see], so that [what it lets them do next].
  - Done when: [an end state someone can observe, with the command, screen, or file that shows it]

[allowed early stops; the state changed, with evidence by path]

## Perspective

[your role and job: the one agent doing the work, or the coordinator that implements nothing, opens no run-book file, and sends every judgment call to whoever started it by message]

## Task

[what to do and what closes it; who meets the result, and what failure costs them]

## Read first

[each binding document you act on, by absolute path and the sections that matter; a document only one worker needs goes in that worker's run-book file]

## Decisions

| decision | source |
| --- | --- |
| [a settled choice] | [said, shown, or inferred, with where] |

## Amendments

[each departure from a binding document, by section, with its source]

## Module map

[a heavy plan only]

```text
modules: [name] is a unit this plan changes, (name) is code it leaves alone
  [unit name]   [the path or paths it owns]          wave [number]
  (module name) [its path]                           unchanged

relations: provider --> consumer : contract, and the data that crosses
  [provider] --> [consumer] : [contract name], [what goes in] in, [what comes out] out
```

## Contracts

[one entry per contract two or more units rely on, fixed unless marked open; a contract only one unit meets gets its line here and its full statement in that unit's run-book file]

### [contract name]

- owner: [the file its declaration lives in, and the one unit that owns that file]
- consumers: [each unit that builds against it]
- status: [fixed | open: what stays open, which unit closes it, and how that unit tells its consumers]

```[language]
[the signature, types, ids, or format in full, as the code will spell them]
```

## Subplans

[only where the plan has subplans: one entry per subplan; this plan states each subplan's edge, and the subplan's own run book holds the rest]

### [subplan name]

- goal: [the subplan's Goal line, word for word]
- owner: [the Roster agent that runs it]
- contracts: [each contract at its edge, by the name the Contracts section uses, as provides or consumes]
- run book: [the absolute path of its run book, under this run book's `subplans/`]

## Coordination

### Roster

| agent | role | work | type, model, effort | owns | starts in | reports to | run-book file |
| --- | --- | --- | --- | --- | --- | --- | --- |
| you | coordinator | runs this plan | [the coordinator's agent type], sonnet, medium | this plan | wave 1 | [the advisor; in a subplan, the agent that started you] | none |
| [name] | [worker, integrator, or researcher] | [in one plain sentence, what it builds, changes, or finds out] | [the agent type the spawning tool takes, the model, and the effort] | [unit, lane, or question] | [wave] | you | [absolute path] |
| [name] | [coordinator of a subplan, or the one agent that works it] | runs the subplan [subplan name] | [`[the coordinator's agent type]`, sonnet, medium, where its run book holds a worker file; otherwise the type and pair its plan warrants] | subplan [subplan name] | [wave] | you | [the subplan's run book, by absolute path] |

### Shared conventions

[each convention two or more agents state or rely on, worded once; copy this part into every prompt]

### Prompts

Each agent's prompt holds a greeting naming its role, the work sentence of its Roster row, the Glossary lines for the terms it uses, the Roster in a `<roster>` tag, Shared conventions in a `<conventions>` tag, the values that fill its placeholders, and the line "Read [its run-book file's absolute path] first; it holds your work." Hand each run-book file over by path, unread. Pass each agent's model and effort on the spawn call. [with subplans: The prompt of an agent that runs a subplan holds its run book's absolute path, the absolute path of `plan.md` in it, that plan's Goal line, and the line "Report to me."]

### Waves

Wave [number]: [the units in it, or the subplan it runs]

1. before: [what must be true, as a command and its passing result]
2. create: [each exact command for what the wave needs]
3. start: [each agent, all in one message, in the background]
4. while they run: wait for reports, and act only by the Messages table
5. ends when: [every worker reported landed, and the named check passes]

### Messages

| event | from | to | holds |
| --- | --- | --- | --- |
| [an event in one agent's work that changes what another does] | [sender] | [receiver] | [what the message holds] |

Every final report opens `landed [SHA] [subject]` or `blocked: [question]`, then what changed, then what the next wave must know.

### Escalation

- A question this plan's text answers, or one a command or a read settles: answer it from the quoted line, or run or read it and answer.
- Everything else goes to whoever started you, by message, as the Messages table states: a choice among approaches, a change to any contract, a change to who owns a path, a change to the order of waves, a question about what an outcome means, [each further kind this plan names]. Mark as a person's to settle each one that drops or changes a target outcome, and any deletion, push, or publication this plan's text does not hold word for word.
- While a question is out, stop only the lanes it concerns.

## Work

[the waves in order, each naming its units; then, in wave order, foundation first: with workers, one entry per unit or lane; with one agent, one block per unit]

### [unit name] (wave [number])

[with workers: the entry]

- worker: [the agent from the Roster]
- owns: [each path, with the functions or regions where another unit changes the same path; nothing outside them]
- provides: [contracts it implements, by name]
- consumes: [contracts it builds against, by name]
- waits on: [none, or each unit with the code this one needs from it]
- run-book file: [absolute path of `unit-[unit name].md`]; hand it to the worker by path, unread

[with one agent: the block, adding to owns, provides, consumes, and waits on]

- makes true:
  - [one behavior per line: what a person or a consuming unit observes once the unit lands, with the command or the observation that shows it]
- owes: [each kind of output beyond the source: tests for each behavior, written and seen failing before the code that passes them; docs; a migration]
- known in advance: [each fact planning found that reading the owned paths would miss; or leave the line out]
- check: [the command that runs only the tests this unit adds or changes, its passing result, and the defect it catches; the full suite and the commit hook's work left unrun]

[with lanes: the lane entries and the finish block, from the lane template, in place of the bare unit entries]
[with several repositories: a repository block each, from the repository template]
[with a handoff: Work split per session, each part ending in a handoff note from the handoff template]

## Tooling

[the exact command for each check and build you run, with its result on the branch as it stands and the date run]

## Constraints

[what every work unit keeps; what the work leaves standing; how a contract changes; that every commit goes through the hooks]

## Invitations

[forks you settle alone, each with every result leaving the plan's next steps unchanged, and where you record each; what stops the work, limited to a failed step or evidence contradicting a settled premise, and what you report then]

## Verification

[checks on the whole, one per "Done when" line, each with every way it could pass with its defect present and what closes that; the one suite run before the work is declared done; each check left to a person, with steps and passing result]
````
