# `approve`

For every `approve` call, optimize for a recorded approval of exactly the text the user approved.

## Call

Run the call only after ExitPlanMode returned approval.

```bash
runbook approve --runbook [rb]
```

## Response

- On `"ok": true`, read `hand-over.md`, in the directory this file is in.

## Refused

Each file below is in the directory this file is in.

- `not_published` -> read `refused/not_published.md`
- `plan_changed` -> read `refused/plan_changed.md`
- `plan_mode_file_changed` -> read `refused/plan_mode_file_changed.md`
- `open_records` -> read `refused/open_records.md`
- `no_unit` -> read `refused/no_unit.md`
