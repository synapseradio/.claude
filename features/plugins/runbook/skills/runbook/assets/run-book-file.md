# Run-book file

One file per worker and researcher, in the run book, written for that one reader. Replace each square bracket with what it describes. Leave each angle-bracketed placeholder, such as `<worktree>`, for the run to fill.

Open every file with this header, so an agent that opens the wrong file knows at the first lines.

```markdown
# [reader]: [what it builds or answers, in a few words]

- reader: [the one agent or lane, by its Roster name]
- not needed by: the coordinator and every other agent; each works from the plan alone
- plan: [the absolute path of `plan.md` in the run book]; read its Glossary, Constraints, Shared conventions, and the contracts [names] before the rest of this file
- run book: [the run book's absolute path]; put your working files under its `artifacts/` and your logs under its `logs/`
- filled by your prompt: [each angle-bracketed placeholder below, or none]
```

`runbook.py init --file [name].md` writes this header into each new run-book file, so keep it the first block in this file fenced as `markdown`.

Then the body, by the reader's kind:

- a lane: the lane file body the lane template gives
- a unit, where the plan has no lanes: the unit body below
- a researcher: the researcher body below

## Unit body

```markdown
- owns: [each path the unit may change; nothing outside them]
- checks: [the command that runs only the tests this unit adds or changes, with its passing result]; leave unrun the full suite, other units' tests, and what the commit hook runs: [the hook's formatter, linter, and type check, by name]
- report: one final message to the coordinator, opening `landed [SHA] [subject]` or `blocked: [question]`, then what changed, then what the next wave must know. A contract found wrong is reported, never changed.

## Work

### [unit name]

- makes true:
  - [one behavior per line: what a person or a consuming unit observes once the unit lands, with the command or the observation that shows it]
- owes: [each kind of output beyond the source: tests for each behavior, written and seen failing before the code that passes them; docs; a migration]
- known in advance: [each fact planning found that reading the owned paths would miss; or leave the line out]
- delegates: [none, or each part of the unit whose every step can be written now, given to a delegate on haiku with those steps; you write each prompt, and each reports to you]
- yours to settle: the test cases, and everything inside the owned paths that no contract states
[for a worker on haiku, replace "yours to settle" with numbered steps, each with its path, its exact change, and its check]

## Notes
```

## Researcher body

```markdown
- question: [the unknown to settle, and what counts as an answer]
- writes to: [the absolute path of the file that receives the answer]
- consumed by: [the unit that builds on the answer]
- report: one final message to the coordinator, holding the answer and the path it was written to

## Notes
```

Every file closes with an empty `## Notes` heading. Its reader adds there each decision it makes that a later agent on the same slice would need, so a replacement resumes from the file; say so in the file's last body line.
