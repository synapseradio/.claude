# `document put`

For every `document put` call, optimize for one free text file from planning that a later reader needs whole and no field holds.

## Call

```bash
runbook document put --runbook [rb] <<'TEXT'
{"name": "[a file name that says what it holds, such as render-findings.md; any name but readiness.md]"}

[the content, whole]
TEXT
```

## Fill

- Send the object alone on the first line, one blank line, then the content as it will stand.

## Refused

Each file below is in the directory this file is in.

- `body_missing` -> read `refused/body_missing.md`
- `stage_closed` -> read `refused/stage_closed.md`
