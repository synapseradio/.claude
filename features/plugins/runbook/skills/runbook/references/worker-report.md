# `worker report`

For every `worker report` call, optimize for a record of each report's first line as the worker wrote it.

## Call

```bash
runbook worker report --runbook [rb] <<'JSON'
{"worker": "[the worker's Roster name]",
 "first_line": "[the report's first line, as written; or the words no report where the agent ended without one]"}
JSON
```

## Response

- `status` is what the report made of the worker: `running` after a first line that opens `landed`, and otherwise `blocked`, `answered`, or `failed`.

## Refused

Each file below is in the directory this file is in.

- `run_not_live` -> read `refused/run_not_live.md`
- `worker_not_reporting` -> read `refused/worker_not_reporting.md`
