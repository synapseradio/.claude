# `unit read`

For every `unit read` call, optimize for reading one unit's record, notes, and files only when a step or a question names that unit.

## Call

```bash
runbook unit read --runbook [rb] <<'JSON'
{"unit": "[the unit's name, as record list, status, or a worker's holds gives it]"}
JSON
```

## Response

- `unit` is the record.
- `worker` is the stored worker that holds it, or null.
- `contracts` are the records it provides or consumes.
- `plan` holds the glossary, constraints, and conventions.
- `notes` holds what was written on this unit, oldest first.
- `context` and `logs` name its files.
- `landing` is its landing, or null.
- `units` names the units it holds and `ancestors` the units it is under. Read each under its own name.

## Refused

Each file below is in the directory this file is in.

- `record_missing` -> read `refused/record_missing.md`
