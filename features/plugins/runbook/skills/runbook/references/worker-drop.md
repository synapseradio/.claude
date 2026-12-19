# `worker drop`

For every `worker drop` call, optimize for a Roster that lists only workers the waves still need.

## Call

```bash
runbook worker drop --runbook [rb] <<'JSON'
{"name": "[the worker's Roster name]"}
JSON
```

## Refused

Each file below is in the directory this file is in.

- `worker_missing` -> read `refused/worker_missing.md`
- `worker_has_files` -> read `refused/worker_has_files.md`
