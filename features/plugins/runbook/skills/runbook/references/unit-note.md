# `unit note`

For every `unit note` call, optimize for a note the next agent on that unit can carry on from.

## Call

```bash
runbook unit note --runbook [rb] <<'JSON'
{"unit": "[the unit's name]",
 "note": "[what changed, by path; each check run, with its result; each decision, with its reason; what remains]"}
JSON
```

## Refused

Each file below is in the directory this file is in.

- `record_missing` -> read `refused/record_missing.md`
