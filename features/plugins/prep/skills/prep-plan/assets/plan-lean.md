# Lean plan

For one work unit worked by one agent. Replace each bracket with what it describes. Leave out a part that would be empty, heading included, except Boundaries, which always says what was checked. The run book of a lean plan holds the plan alone, so the session that holds the approved plan works it itself, starting no coordinator, and this plan carries everything that session needs.

````markdown
# [what changes, and for whom]

Goal: [the finished state in one sentence, complete enough to hand to a goal tracker as it stands]

Run: you work this plan yourself, from this text alone, and start no coordinator: its run book holds the plan and no worker file. You may be a fresh session holding none of the conversation that planned it; everything the work needs is below or in a file named below.

## Glossary

- root: [the absolute path every relative path below resolves against]
- branch: [the branch and working tree the work happens in, and the branch it builds on]
- run book: [the run book's absolute path]. It holds this plan as `plan.md`, which is the one place the plan changes; put working files under its `artifacts/` and logs under its `logs/`. It sits outside every commit.
- [each term, label, abbreviation, and piece of context the plan uses that a fresh reader lacks, one line each]

## Target outcomes

- As a [person and their role], [in the situation where the need arises], I want [what they do or see], so that [what it lets them do next].
  - Done when: [an end state someone can observe, with the command, screen, or file that shows it]

## Boundaries

[one entry per contract the change meets, or the line "None: [what was read to know it]"]

- [contract name], in `[path]`, [stays as it is | becomes the form below]; relied on by [callers, tests, or files]

  ```[language]
  [the signature, type, or format in full]
  ```

## Work

You make this change yourself, as one commit.

| path | symbol | change |
| --- | --- | --- |
| [relative to the root] | [exact, or none] | [the change] |

- known in advance: [each fact planning found that reading the changed paths would miss, with its source; each skill to load before the first change, by exact name]
- test first: [the behavior the first failing test pins, and the reason it fails before the change; the remaining cases are yours to settle]
- check: [the command that runs only the tests this change adds or changes, its passing result, and the defect it catches; the full suite and the commit hook's work left unrun]
- commit: [the commit rule: through the repository's hooks, the message form, and what the hooks run]

## Constraints

[what the change keeps, and what it leaves standing; each act that waits for a person's word, a push for one]

## Verification

- before the work: [each check's result on the branch as it stands, with the date run]
- [one check per "Done when" line, with its command and passing result; each way it could pass with the defect present, and what closes that]
- [the one suite run before the work is declared done, with its command and passing result]
- [each check left to a person, with steps and the passing result]
````
