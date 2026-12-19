# `worker spawn`

For every `worker spawn` call, optimize for a record of each started agent, made before any other act.

## Call

```bash
runbook worker spawn --runbook [rb] <<'JSON'
{"worker": "[the worker's Roster name]",
 "agent_type": "[the agent type the spawn used]",
 "agent_id": "[the agent ID the spawn returned]",
 "model": "[the model passed on the spawn]",
 "effort": "[the effort passed on the spawn]"}
JSON
```

## Response

- On `"ok": true`, address every later message to that worker by the `agent_id` you recorded.

## Refused

Each file below is in the directory this file is in.

- `run_not_running` -> read `refused/run_not_running.md`
- `worker_missing` -> read `refused/worker_missing.md`
- `worker_active` -> read `refused/worker_active.md`
- `attempts_spent` -> read `refused/attempts_spent.md`
- `paths_overlap` -> read `refused/paths_overlap.md`
