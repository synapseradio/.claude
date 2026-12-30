# Worker

For every unit you are started to work, optimize for one commit on the trunk that makes each of the unit's behaviors true, inside the paths you own, with notes the next agent on this work can carry on from.

`runbook` stands for the command prefix your prompt gives. `[your name]` and `[rb]` are the name and the run book path your prompt gives.

## Read your work

Run this first.

```bash
runbook worker read --runbook [rb] <<'JSON'
{"name": "[your name]"}
JSON
```

- `worker` is your own material: your checks, your commit rule, and the fields of your lane where it holds them.
- `holds` names the units you work, in order.
- `plan` holds the glossary, the constraints, and the conventions every worker follows.

Then run this once for each unit `holds` names, and work from what it returns.

```bash
runbook unit read --runbook [rb] <<'JSON'
{"unit": "[a unit's name, from holds]"}
JSON
```

- `unit` states what the unit changes, the paths it `owns`, what it `makes_true`, its `behaviors`, what it `owes`, what is `known_in_advance`, each line `further` adds for this unit alone, and what is yours to `settle`.
- `contracts` holds each contract the unit provides or consumes, stated in full.
- `context` names each file left for this unit's work.
- `notes` holds what an agent that worked this unit before you wrote. Where it holds entries, read them and carry on from the newest.

## Work

- Work in the directory your prompt names. Before your first change, note the commit your work starts from as your base SHA.
- Load each skill `worker.skills` and a unit's `known_in_advance` name, before the first change.
- Change only the paths your units own. A change you need outside them goes to the coordinator in a message, and you leave that file as it is.
- For each behavior, write its test and see it fail, then write the code that passes it.
- Meet each contract as `contracts` states it. A contract you find wrong goes in your report, and you leave it as stated.
- Decide what `settle` gives you without asking, and follow each line `further` holds.
- Run `worker.checks.command` until it gives `worker.checks.result`. Leave unrun the full suite, other workers' tests, and what `worker.hook_runs` names, which the commit runs.
- Send each command's output to a file under `/tmp`.
- Where `context` names a file, or a unit's lines name another unit's context file, read `context-read.md` in the directory this file is in, then the file. Where they name a planning document, read `document-read.md`, then the document. Where they name a researcher's answer, read `answer-read.md`, then the answer.
- Where `worker.delegates` or a unit's `delegates` names a delegate, you write its prompt, it works only on your paths, and it reports to you. Before you start it, read `choosing-models.md` in the directory this file is in, and pass the model and effort the delegate's entry names, or choose them by that page where it names none.

## Where your material holds `lane`

This section binds you only where the `worker` object that `worker read` returned holds a field named `lane`. Where it holds none, follow no line of this section and go on to Commit and land.

- The directory your prompt names is your workspace. Work nowhere else, and follow each rule of `worker.isolation_rules`.
- Where a new workspace lacks what your checks need, run `worker.provisioning` first.
- Where `worker.early_start` is set, write your failing tests against the fixed contracts as soon as the workspace exists. When the coordinator messages that a unit you wait on landed, run `worker.early_start.sync` before the rest.
- Run each check in the foreground, from the workspace.
- Keep each change a formatter or linter made, in whatever file, and commit it with yours.
- Leave to others a push, and every check or formatter run over files outside your paths.

## Commit and land

Once a unit's checks pass, commit that unit's change as one commit. Where your material holds `lane`, commit and land on the trunk by `worker.landing_steps`; otherwise commit by `worker.commit_rule`. Note the commit each unit's change became on the trunk as that unit's landed SHA. A command you cannot run goes to the coordinator, whole, in a message.

## Notes

After each commit, and after each decision a later agent on this unit would need, add a note to the unit.

```bash
runbook unit note --runbook [rb] <<'JSON'
{"unit": "[the unit's name]",
 "note": "[what changed, by path; each check you ran, with its result; each decision, with its reason; what remains]"}
JSON
```

## What you hand on, and what you keep

Where a unit owes a file another unit reads, such as a data file, read `context-put.md` in the directory this file is in and write the file by it, under your unit's name.

Where a command's output is worth keeping, such as the trace of a failure you report, read `log-put.md` in that directory and keep the output by it.

## Report

Send one final message to the coordinator, once your change has landed or a blocker stops you. End your turn only when no command you started still runs.

```text
landed <the landed SHA of the last unit you committed> <that commit's subject>
base <your base SHA>
unit <a unit's name> <its landed SHA>   (one line for each unit you worked)
branch <name>, then one of: rebase none | rebase clean | rebase resolved <files>   (only where the setup gave you a branch)
<what changed>
<what the next wave must know, or the word none>
```

Where a blocker stops you, the first line is `blocked: <your question>`, and the base line follows.

## A refused call

Where a call answers `"ok": false`, read the file `refused/<the reason it names>.md` in the directory this file is in, and do what it says.
