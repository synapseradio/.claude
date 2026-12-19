# Lane entry, lane file, and finish block

A lane is one worker's own copy of the repository's files, its workspace, holding one or more work units. Use the lane templates where the plan's isolation size record names a mechanism, and the finish block in every plan whose `worked_by` in `runbook status` is `coordinator`.

The plan guarantees isolation in these words: each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks. The owns lines carry the first half. The installing setup carries the second: whatever it provides for making a workspace, committing in it, landing its change on the trunk, and removing it. The templates state the guarantee and leave that mechanism open, so fill each bracket that asks for the setup's commands from the isolation size record and the tool records.

Each lane has two parts. The lane entry goes in the plan's Work part and holds what the coordinator acts on. The lane file goes in the run book as `lane-`, the lane's name, then `.md`, and holds what the lane's worker acts on. One finish block closes the plan's Work part.

Replace each square bracket with what it describes. No square bracket of a template stays in a plan or a file. Leave each angle-bracketed string as it is, since the run fills it: `<workspace>` is the absolute path of the lane's workspace, which the coordinator puts into the worker's prompt. Every line of each template is required.

## Lane entry

```markdown
### Lane [lane name] (wave [number])

- worker: [the agent from the Roster]
- units: [the work units this lane holds, in order]
- makes true:
  - [one line per unit: the unit's name, then in one sentence what a person or a consuming unit observes once it lands; the behaviors in full stay in the lane file]
- owns: [each path the lane may change, relative to the root, and, for each path another lane also changes, the functions or regions of it this lane owns; nothing outside them]
- provides: [each contract this lane implements, by name; or none]
- consumes: [each contract this lane builds against, by name; or none]
- waits on: [none, or each lane that lands before this lane's work starts, each with the code of it this lane needs; a file both lanes change makes no wait]
- early start: [none, or "red tests against fixed contracts", with the earlier wave whose create step makes this lane's workspace, and the instruction to message the worker as each awaited lane lands]
- base: [the state the lane's workspace starts from: the trunk as it stands when the lane's wave begins, or the lane this one stacks on]
- workspace: [each exact command by which the setup's mechanism, as the isolation size record names it, gives this lane a workspace starting from its base]; put the absolute path it gives into the worker's prompt as `<workspace>`
- run-book file: [the absolute path of the lane's file]; hand it to the worker by path, unread
```

## Lane file body

This body sits under the run-book file header.

```markdown
- provisioning: [the commands that install what this lane's checks need, run in `<workspace>` before the first change where the setup leaves a new workspace unprovisioned; or none]
- owns: [the lane entry's owns line, word for word]
- isolation: you work in `<workspace>` and nowhere else. Each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks. [what in this setup provides that for the lane, as the isolation size record names it, and each rule of it the worker follows]
- checks: [the command that runs only the tests this lane adds or changes, through the runner's file or name filter, with its passing result], each run in the foreground from `<workspace>`; leave unrun the full suite, other lanes' tests, and what the commit hook runs: [the hook's formatter, linter, and type check, by name]
- leave undone: a push; a check, suite, or formatter run over files outside your owns line; an edit outside your owns line, a shared file such as a README or a module holding a contract included, which goes to the coordinator in a message; an end to your turn while a command you started still runs in the background; a revert or hand edit of what a formatter or linter changed, since every such change, in a file outside your owns line too, stays as the tool left it and goes into your commit
- skills: [none, or each skill that bears on this lane's task, by exact name, each loaded before the first change]
- delegates: [none, or each agent you may spawn, in the order they run, a test writer ahead of the implementation for one, with haiku named for each part whose every step can be written now]; you write each one's prompt, each works only inside `<workspace>` on this lane's files, and each reports to you
- early start: [none, or: write your red tests as soon as `<workspace>` exists, against the fixed contracts alone; when the coordinator messages that an awaited lane landed, bring the trunk's new commits into `<workspace>` before the rest, with the command the setup gives for it, written out here]
- commit and land: before your first change, note the commit `<workspace>` starts from as your base SHA. Once the checks pass, land your change on [the trunk] as one commit: [each step by which this setup commits in a workspace and lands its change on the trunk, with its exact commands]. Note the commit your change became on the trunk as your landed SHA. You alone answer for `<workspace>`: every change, commit, check, and landing step in it is yours. A command you cannot run goes to the coordinator, whole, in a message.
- report: once the lane has landed or a blocker stops it, one final message to the coordinator, opening `landed <SHA> <subject>` with your landed SHA, or `blocked: <question>`, then `base <SHA>` with your base SHA, then, where the setup gave you a branch, `branch <name>` and one of `rebase none`, `rebase clean`, or `rebase resolved <files>`, then what changed, then what the next wave must know. A contract found wrong is reported, never changed.

## Work

[each of the lane's work units in order, as the lines below]

### [unit name]

- makes true:
  - [one behavior per line: what a person or a consuming unit observes once the unit lands, with the command or the observation that shows it]
- owes: [each kind of output beyond the source: tests for each behavior, written and seen failing before the code that passes them; docs; a migration]
- known in advance: [each fact planning found that reading the owned paths would miss; or none]
- yours to settle: [the test cases, and everything inside the owned paths that no contract states; for a worker on haiku, numbered steps in place of these words, each with its path, its exact change, and its check]

## Notes
```

## Finish block

```markdown
### Finish

- after: every worker lands, each with a landing record that `runbook land` wrote
- on the trunk: [the work that needs every landing, cleanup and deletions for one; or none]
- simplify: [none, where no tool record names a skill that simplifies landed code; otherwise: send whoever started you the message "every worker landed; the simplify run is yours", after which that agent runs the skill once over the source code the workers landed, from the trunk commit at planning to the trunk's tip, makes each change it calls for, and commits them on the trunk, before the suites and before any push; landed changes holding only prose get no run]
- suites: [each suite's command, run once on the trunk, with its passing result]
- outcomes: [each "Done when" check on the whole, with its command and passing result]; record each result with `runbook log --kind check`
- report: one line per worker, from its landing record as `runbook land` printed it: the worker, the landed SHA and subject, the base SHA, the range between them, and the diff command, which shows that worker's whole change; the branch and the rebase outcome where the record holds them. Name each worker that has no landing record.
```
