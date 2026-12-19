# `status`

For every `status` call, optimize for acting on what the run book stores in place of what you recall.

## Call

```bash
runbook status --runbook [rb]
```

## Response

- `stage` and `pass` say where planning stands.
- `wait` says what planning waits on.
- `worked_by` says who works the plan. Take it as it prints.
- `form` is `lean` or `brief`.
- `plan` is the path of the rendered plan.
- `open.must_verify` and `open.must_determine` list the ids of the records of those kinds that read open.
- `published.current` false says the plan changed since it was published.
- `run.state`, `run.wave`, and `run.workers` say where a run stands, a blocked worker's question included.
- `units` lists each unit by `name` and `parent`, with the worker that holds it, the names of its `context` files and `logs`, and whether it `landed`.
- `workers` lists each stored worker by `name`, `role`, `units`, `agent_type`, `model`, and `effort`.
- `questions` lists each researcher's question, with its `answer` once one is stored.
- `documents` lists each planning document by `name`.
- `handoffs` lists each handoff note by `session`.

## Refused

This command returns no reason of its own.
