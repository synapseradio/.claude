# Handoff note

The plan ends each session's part with a step that fills this note, and opens the next part with a step that reads it. The plan writer copies the template into the closing step, with the note's file name. The executor fills the brackets when the session ends and writes the note with `runbook put --runbook DIR --file artifacts/NAME.md --output`, the note on stdin. The next session reads it with `runbook read --runbook DIR --file artifacts/NAME.md`. The note carries only what the plan could not know.

Replace each square bracket with what it describes. Every line is required; a line with nothing to report says "none".

## Handoff note template

```markdown
# Handoff after [the session part's name], [date]

- plan: [the absolute path of `plan.md` in the run book, and the part the next session starts at]
- run: [the `run` object that `runbook status` prints for the run book: its state and its wave]
- landed: [each commit's SHA and subject, with its base SHA; with a coordinator, each landing record as `runbook land` printed it]
- state: [each branch and workspace still open, and what `git status --short` prints in each, which is nothing]
- waiting on: [the review, deploy, job, or answer the next session needs, and the command or page that shows it arrived]
- learned: [each fact found during the work that the plan lacks, with its source]
- changed: [each contract or decision amended since the plan was approved, quoted as `plan.md` now states it after `runbook edit`, with who agreed]
- open: [each question still unanswered, with the options and who can answer]
- first step: [the one command the next session runs after it reads this note, and its expected result]
```
