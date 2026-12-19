# `context put`

For every `context put` call, optimize for one file that bears on one unit's work, whole, under a name its reader is given.

## Call

```bash
runbook context put --runbook [rb] <<'TEXT'
{"unit": "[the unit the file bears on: for a planner, the unit whose work reads it; for that unit's own agent, its unit]",
 "name": "[a file name that says what it holds, such as fallback-table.tsv]"}

[the content, whole]
TEXT
```

## Fill

- Send the object alone on the first line, one blank line, then the content as it will stand.

## Refused

Each file below is in the directory this file is in.

- `body_missing` -> read `refused/body_missing.md`
- `record_missing` -> read `refused/record_missing.md`
