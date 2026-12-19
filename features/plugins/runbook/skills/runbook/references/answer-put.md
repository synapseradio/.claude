# `answer put`

For every `answer put` call, optimize for one answer the unit that builds on it can use without asking the researcher anything.

## Call

```bash
runbook answer put --runbook [rb] <<'TEXT'
{"worker": "[your own Roster name]"}

[the answer, whole]
TEXT
```

## Fill

- Send the object alone on the first line, one blank line, then the answer as it will stand.
- To change an answer, send it again whole.

## Refused

Each file below is in the directory this file is in.

- `body_missing` -> read `refused/body_missing.md`
- `worker_missing` -> read `refused/worker_missing.md`
