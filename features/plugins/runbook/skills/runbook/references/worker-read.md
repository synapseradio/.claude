# `worker read`

For every `worker read` call, optimize for reading one worker's assignment only when a step or a question names that worker.

## Call

```bash
runbook worker read --runbook [rb] <<'JSON'
{"name": "[the worker's Roster name]"}
JSON
```

## Response

- `worker` is the stored object.
- `holds` names the units it works, in order. Read each with `unit read`.
- `plan` holds the glossary, constraints, and conventions it relies on.
- For a researcher `holds` is empty, and `answer` is null until its answer is stored.

## Refused

Each file below is in the directory this file is in.

- `worker_missing` -> read `refused/worker_missing.md`
