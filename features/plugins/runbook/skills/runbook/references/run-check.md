# `run check`

For every `run check` call, optimize for one logged result per check the plan names.

## Call

```bash
runbook run check --runbook [rb] <<'JSON'
{"command": "[the command that ran, as run]",
 "result": "[passed | failed]",
 "detail": "[the output line that decided it]",
 "story": "[the id of the story whose check it is; leave the field out for a check on the whole]"}
JSON
```

## Refused

Each file below is in the directory this file is in.

- `run_not_live` -> read `refused/run_not_live.md`
- `record_missing` -> read `refused/record_missing.md`
