# `context read`

For every `context read` call, optimize for reading a unit's context file that a step, a question, or your material names.

## Call

```bash
runbook context read --runbook [rb] <<'JSON'
{"unit": "[the unit whose context holds the file]",
 "name": "[the file's name, as unit read lists it under context]"}
JSON
```

## Response

- The content starts below the blank line.

## Refused

Each file below is in the directory this file is in.

- `record_missing` -> read `refused/record_missing.md`
- `context_missing` -> read `refused/context_missing.md`
