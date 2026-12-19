# Run-book file

One file per worker and researcher, in the run book, written for that one reader. `runbook file new --runbook DIR --name NAME.md --reader ROSTER` writes the header below into the new file, then the body its name's prefix selects: `unit-` the unit body, `agent-` the researcher body, and `lane-` the lane file body of the lane template, `runbook show lane-block`.

Replace each square bracket with what it describes. No square bracket of a template stays in a file. Leave each angle-bracketed string, such as `<workspace>`, as it is, since the run fills it.

Every line of the header and of the chosen body is required, apart from a line whose own bracket says when to leave it out.

## Header

Every file opens with this header, so an agent that opens the wrong file knows at the first lines. Keep this block the first fenced block of this file.

```markdown
# [reader]: [what it builds or answers, in a few words]

- reader: [the one agent or lane, by its Roster name]
- not needed by: the coordinator and every other agent; each works from the plan alone
- plan: [the absolute path of `plan.md` in the run book]; before the rest of this file, read its Glossary, Constraints, Shared conventions, and the contracts [names], each through `runbook read --runbook [the run book's absolute path] --file plan.md --section` followed by the heading's text
- run book: [the run book's absolute path]. Of the workers' files in it, open this one alone, and leave every other worker's file and every subplan unopened.
- output: send each command's output and each log to a file in your own working directory, left uncommitted, or under `/tmp`; the run book takes none of it
- notes: add under `## Notes`, through `runbook edit --runbook [the run book's absolute path] --file [this file's name]`, each decision you make that a later agent on the same work would need, so a replacement resumes from this file
- filled by your prompt: [each angle-bracketed placeholder below, or none]
```

## Unit body

For a worker whose plan's isolation size record reads "one worker at a time". A worker that runs beside another takes the lane file body.

```markdown
- owns: [each path the unit may change; nothing outside them]
- checks: [the command that runs only the tests this unit adds or changes, with its passing result]; leave unrun the full suite, other units' tests, and what the commit hook runs: [the hook's formatter, linter, and type check, by name]
- commit and land: before your first change, note the commit your work starts from as your base SHA. Once the checks pass, commit your change as one commit on [the trunk, or the branch the unit lands on], [the commit rule: through the repository's hooks, with the message form], and note that commit as your landed SHA.
- report: one final message to the coordinator, opening `landed <SHA> <subject>` with your landed SHA, or `blocked: <question>`, then `base <SHA>` with your base SHA, then what changed, then what the next wave must know. A contract found wrong is reported, never changed.

## Work

### [unit name]

- makes true:
  - [one behavior per line: what a person or a consuming unit observes once the unit lands, with the command or the observation that shows it]
- owes: [each kind of output beyond the source: tests for each behavior, written and seen failing before the code that passes them; docs; a migration]
- known in advance: [each fact planning found that reading the owned paths would miss; or none]
- delegates: [none, or each part of the unit whose every step can be written now, given to a delegate on haiku with those steps; you write each prompt, and each reports to you]
- yours to settle: [the test cases, and everything inside the owned paths that no contract states; for a worker on haiku, numbered steps in place of these words, each with its path, its exact change, and its check]

## Notes
```

## Researcher body

```markdown
- question: [the unknown to settle, and what counts as an answer]
- writes to: `artifacts/[the answer file's name]` in the run book, through `runbook put --runbook [the run book's absolute path] --file artifacts/[the answer file's name] --output`, with the answer on stdin
- consumed by: [the unit that builds on the answer]
- report: one final message to the coordinator, holding the answer and the path it was written to

## Notes
```

Every file closes with an empty `## Notes` heading, which its reader fills as the header's notes line says.
