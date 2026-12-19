# `handoff write`

For every `handoff write` call, optimize for a note the next session starts from holding only it and the plan.

## Call

```bash
runbook handoff write --runbook [rb] <<'JSON'
{"session": "[the name of the session part you close, as the plan's sessions field names it]",
 "starts_at": "[the part the next session starts at]",
 "landed": [{"sha": "[a commit this part landed]", "subject": "[its subject]", "base": "[its base SHA]"}],
 "state": "[each branch and workspace still open, and what git status --short prints in each; or none]",
 "waiting_on": "[the review, deploy, job, or answer the next session needs, and the command or page that shows it arrived; or none]",
 "learned": ["[one fact found during the work that the plan lacks, with its source]"],
 "changed": ["[one contract or decision changed since the first approval, through a reopen and a new approval, as its record states it now]"],
 "open": ["[one question still unanswered, with the options and who can answer]"],
 "first_step": "[the one command the next session runs after it reads this note, and its expected result]"}
JSON
```

## Fill

- Send every field.
- Send an empty list for a list with nothing to report, and `none` for a text field with nothing to report.

## Refused

Each file below is in the directory this file is in.

- `session_missing` -> read `refused/session_missing.md`
