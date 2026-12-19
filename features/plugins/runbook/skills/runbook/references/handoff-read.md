# `handoff read`

For every `handoff read` call, optimize for starting a session part from what the part before it left.

## Call

```bash
runbook handoff read --runbook [rb] <<'JSON'
{"session": "[the name of the session part that ended before yours]"}
JSON
```

## Response

- `handoff` holds the note's fields. Run its `first_step` first.
- Hold its `learned` and `changed` above the plan's fields where they differ.

## Refused

Each file below is in the directory this file is in.

- `session_missing` -> read `refused/session_missing.md`
- `handoff_missing` -> read `refused/handoff_missing.md`
