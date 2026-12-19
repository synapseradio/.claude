# Lean plan

For a plan whose `form` in `runbook status` is `lean`: one unit record and no subplan, so `worked_by` is `session`. `runbook plan new` writes the template below into `plan.md`, with the run book's path filled. The session that holds the approved plan works it itself and starts no coordinator, so this plan carries everything that session needs.

Replace each square bracket with what it describes. No square bracket of the template stays in a plan.

Every part is required and stays in every lean plan, in this order, with no part added: the title, Goal, Run, Glossary, Target outcomes, Boundaries, Work, Constraints, and Verification. Boundaries with no contract to state holds its None line.

## Lean plan template

````markdown
# [what changes, and for whom]

Goal: [the finished state in one sentence, complete enough to hand to a goal tracker as it stands]

Run: you work this plan yourself, from this text alone, and start no coordinator. You may be a fresh session holding none of the conversation that planned it; everything the work needs is below or in a file named below.

## Glossary

- root: [the absolute path every relative path below resolves against]
- branch: [the branch the work happens on, and the branch it builds on]
- run book: [the run book's absolute path]. It holds this plan as `plan.md`, which is the one place the plan changes. Read it with `runbook read` and change it with `runbook edit`. Send command output to a file under the root, left uncommitted, or under `/tmp`. The run book sits outside every commit.
- `runbook`: the command prefix `[the CLI prefix in full, with the script's absolute path]`. Every `runbook` command in this plan is this prefix, then the command.
- [each term, label, abbreviation, and piece of context the plan uses that a fresh reader lacks, one line each]

## Target outcomes

- As a [person and their role], [in the situation where the need arises], I want [what they do or see], so that [what it lets them do next].
  - Done when: [an end state someone can observe, with the command, screen, or file that shows it]

## Boundaries

[one entry per contract the change meets, in the form below; with none, the one line "None: " followed by what was read to know it, in place of every entry]

- [contract name], in `[path]`, [stays as it is, or becomes the form below]; relied on by [callers, tests, or files]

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

- before the work: [each check's result on the branch as it stands, with the date it was run, written as YYYY-MM-DD]
- [one bullet per "Done when" line of Target outcomes: its check, with the command and passing result, each way the check could pass with the defect present, and what closes that]
- [the one suite run before the work is declared done, with its command and passing result]
- [one bullet per check left to a person, with its steps and passing result]
````
