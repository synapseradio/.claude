# `pass move`

For every `pass move` call, optimize for a move the pass's Next guard chose.

## Call

```bash
runbook pass move --runbook [rb] <<'JSON'
{"to": "[align | size | gather | settle | ask | write | verify | exit]"}
JSON
```

## Response

- On `"ok": true` the pass you left has ended. Read the reference named for `to`, in the directory this file is in, such as `settle.md` for `settle`.

## Refused

Each file below is in the directory this file is in.

- `stage_closed` -> read `refused/stage_closed.md`
- `move_not_legal` -> read `refused/move_not_legal.md`
- `gate_unmet` -> read `refused/gate_unmet.md`
