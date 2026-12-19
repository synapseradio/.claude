# `answer read`

For every `answer read` call, optimize for reading a researcher's answer that a step, a question, or your material names.

## Call

```bash
runbook answer read --runbook [rb] <<'JSON'
{"worker": "[the researcher's Roster name]"}
JSON
```

## Response

- The answer starts below the blank line.

## Refused

Each file below is in the directory this file is in.

- `worker_missing` -> read `refused/worker_missing.md`
- `answer_missing` -> read `refused/answer_missing.md`
