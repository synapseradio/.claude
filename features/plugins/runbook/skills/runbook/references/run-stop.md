# `run stop`

For every `run stop` call, optimize for a stopped run that says in your caller's words why it stopped.

## Call

```bash
runbook run stop --runbook [rb] <<'JSON'
{"why": "[the words of the answer that ended the run]"}
JSON
```

## Refused

Each file below is in the directory this file is in.

- `run_not_stoppable` -> read `refused/run_not_stoppable.md`
