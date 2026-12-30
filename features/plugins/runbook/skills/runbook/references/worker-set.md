# `worker set`

For every `worker set` call, optimize for one stored worker whose reader can start from its object, its units' records, and nothing else.

## Call

```bash
runbook worker set --runbook [rb] <<'JSON'
[one object from the two below]
JSON
```

Send the object of the worker's role, with each bracket replaced by what it describes.

```json
{"name": "[the worker's Roster name]",
 "role": "[worker | integrator]",
 "agent_type": "[the agent type the coordinator starts it as]",
 "model": "[the model, chosen by choosing-models.md]",
 "effort": "[the effort, chosen by choosing-models.md]",
 "work": "[one sentence: what it builds or changes]",
 "units": ["[each unit record's name it holds, in the order it works them; a unit that holds units stands for every unit under it]"],
 "summary": "[what it builds, in a few words]",
 "checks": {"command": "[the command that runs only the tests this worker adds or changes, through the runner's file or name filter]",
            "result": "[its passing result]"},
 "hook_runs": "[what the commit hook runs, by name: its formatter, linter, and type check]",
 "commit_rule": "[only where lane is left out: the commit rule, through the repository's hooks, with the message form]",
 "skills": "[each skill that bears on this work, by exact name; leave the field out for none]",
 "delegates": "[each agent it may spawn, in the order they run, each with its model and effort, chosen by choosing-models.md; leave the field out for none]",
 "provisioning": "[the commands that install what its checks need in a new workspace; leave the field out for none]",
 "lane": "[only where the isolation size record names a mechanism: the lane's name]",
 "base": "[with lane: the state its workspace starts from, the trunk as its wave begins or the lane it stacks on]",
 "workspace": ["[with lane: each exact command by which the mechanism gives this lane a workspace from its base]"],
 "isolation_rules": "[with lane: what in this setup keeps this worker's changes apart from every other worker's, and each rule of it the worker follows]",
 "landing_steps": "[with lane: each step by which this setup commits in a workspace and lands the change on the trunk, with its exact commands]",
 "early_start": {"wave": [with lane: the number of the earlier wave whose create step makes this workspace; leave the field out for none],
                 "sync": "[the command that brings the trunk's new commits into the workspace once a unit it waits on lands]"}}

{"name": "[the researcher's Roster name]",
 "role": "researcher",
 "agent_type": "[the agent type the coordinator starts it as]",
 "model": "[the model, chosen by choosing-models.md]",
 "effort": "[the effort, chosen by choosing-models.md]",
 "work": "[one sentence: what it finds out]",
 "wave": [the number of the wave it starts in],
 "summary": "[what it answers, in a few words]",
 "question": "[the unknown to settle, what counts as an answer, and each input it reads: a planning document by name, a unit's context file by the unit's name and the file's name, or another researcher's answer by that researcher's name]",
 "consumed_by": "[the unit that builds on the answer]"}
```

## Fill

- Send the whole object each time. To change a stored worker, send it again whole under the same name.
- Store a worker only for an agent that works a unit of the plan or answers a question for the run. Store no worker for a delegate you start during planning, and none for a session that works the plan itself.
- Write a bracket that stands outside double quotes as a bare number.
- `choosing-models.md` is in the directory this file is in.

## Refused

Each file below is in the directory this file is in.

- `record_missing` -> read `refused/record_missing.md`
- `worker_has_files` -> read `refused/worker_has_files.md`
