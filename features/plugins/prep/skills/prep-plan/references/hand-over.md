# Handing the plan over

Read this when ExitPlanMode returns an approval, or when you hold an approved plan and none of the conversation that wrote it. The run book's contents decide who works the plan.

Take the run book's absolute path from the plan's Glossary. Run `uv run --python 3.15 --no-project [the skill's directory]/scripts/runbook.py status --runbook [the run book]`, with the skill's directory as `SKILL.md` names it, and read `worked_by` in the object it prints. Then take the first arm that fits.

```text
hand over
  | worked_by is "session"
      = work the plan yourself, from plan.md in the run book, as its executor,
        and start no coordinator
  | worked_by is "coordinator", and you hold a tool that starts agents
      = read the run book before you delegate, by the steps below -> start
        the coordinator -> advise it
  | otherwise
      = show that this session cannot start the plan's agents, and stop
```

The run book holds the plan. The text ExitPlanMode showed is a copy of it, so read `plan.md` and change the plan only there.

## Read the run book, then start the coordinator

1. Read `plan.md` whole, then every path `status` lists under `worker_files`, whole. For each object under `subplans`, read its `plan` and its `worker_files` the same way, to any depth. These reads are what you answer the coordinator from.
2. Start the coordinator agent the plan's Roster names, once, in the background, at the model and effort its Roster row names, `sonnet` and `medium` where the row names none. Its prompt holds the run book's absolute path, the absolute path of `plan.md`, the plan's Goal line, the Glossary lines for the terms that line uses, and nothing else of the plan's content.

## Advise the coordinator

The coordinator orchestrates and makes no judgment call. Each one reaches you as a message.

- Answer each question from the plan, the run-book files you read, and what you hold. Send each answer by message.
- Put each question it marks as a person's to settle to the user in an asking call, as the skill's "Asking the user" section directs, and send the user's answer on word for word.
- Where an answer changes a contract or the plan's text, send the changed statement in full. The coordinator writes it into `plan.md` and sends it to each worker it binds.
- Carry out each act the plan's Finish gives to whoever started the coordinator, a simplify run for one.
- Relay its reports to the user.
- Leave every other file the plan covers to the coordinator and its workers.
