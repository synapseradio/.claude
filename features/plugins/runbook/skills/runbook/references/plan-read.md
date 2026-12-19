# `plan read`

For every `plan read` call, optimize for acting on the plan as stored.

## Call

```bash
runbook plan read --runbook [rb]
```

## Response

- `plan` holds every plan field, null where unset.
- The units, contracts, stories, and decisions are records. Read them with `record list`.

## Refused

This command returns no reason of its own.
