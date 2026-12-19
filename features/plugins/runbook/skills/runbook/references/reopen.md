# `reopen`

For every `reopen` call, optimize for a plan that returns to planning only on the user's word.

## Call

```bash
runbook reopen --runbook [rb]
```

## Response

- On `"ok": true`, planning stands at the settle pass. Read `settle.md`, in the directory this file is in.

## Refused

Each file below is in the directory this file is in.

- `not_closed` -> read `refused/not_closed.md`
- `run_live` -> read `refused/run_live.md`
