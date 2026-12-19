# `wait set`

For every `wait set` call, optimize for a stored wait that tells a fresh planner what planning stands still for.

## Call

```bash
runbook wait set --runbook [rb] <<'JSON'
[one object from the three below]
JSON
```

Send the object of what planning waits on, with each bracket replaced by what it describes.

```json
{"on": "answer",
 "from": "[user where the user started you | caller where an agent started you]"}

{"on": "delegate",
 "note": "[what the delegate was asked, in a few words]"}

{"on": "mission",
 "record": "[the id of the mission's side record]"}
```

## Refused

Each file below is in the directory this file is in.

- `not_planning` -> read `refused/not_planning.md`
- `record_missing` -> read `refused/record_missing.md`
