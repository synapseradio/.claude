# `record list`

For every `record list` call, optimize for working from the records as stored, each cited by its id.

## Call

```bash
runbook record list --runbook [rb]
```

## Response

- `records` holds every record with its `kind`, `id`, and fields, in the order added. Take each id you pass to another call from here.

## Refused

This command returns no reason of its own.
