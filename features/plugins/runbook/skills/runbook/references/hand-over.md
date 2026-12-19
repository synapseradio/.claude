# Handing the plan over

Use this once the exit pass has run `runbook approve` on an approved plan, or when you hold an approved plan and none of the conversation that wrote it. The run book's state decides who works the plan. `runbook` below is the command prefix `SKILL.md` states in full, and an approved plan's Run line carries it written out.

Take the run book's absolute path from the plan's Glossary. Run `runbook status --runbook [the run book]`, and read `stage` and `worked_by` in the object it prints. Then take the first arm that fits.

```text
hand over
  | stage is anything but "approved"
      = run `runbook approve --runbook [the run book]` -> on exit 0, run
        `status` again and take this guard again -> on exit 1, the plan
        changed since it was published: publish it again by the skill's
        exit pass, so the user approves the text `plan.md` holds now; after
        two such rounds show the user what `approve` printed, and stop
  | worked_by is "session"
      = work the plan yourself, from `plan.md` in the run book, as its
        executor, and start no coordinator
  | worked_by is "coordinator", and your tool list holds a tool that
    starts agents
      = run `runbook handover` and start the coordinator before any edit,
        by the steps below -> advise it
  | otherwise
      = show the user the object `status` printed and that this session
        cannot start the plan's agents, and stop
```

The run book holds the plan. The text ExitPlanMode showed is a copy of it, so the plan changes only in `plan.md`.

## Start the coordinator

Take these steps before any edit of yours, and make no edit to a file the plan covers afterwards.

1. Run `runbook handover --runbook [the run book]`, and read everything it prints: an object that lists the path of the plan, of each worker file, of each artifact, and of each subplan's run book with its files, then a summary of the planning state, then the text of each design artifact. This output and the plan you already hold are what you answer the coordinator from. Open no worker file and no subplan now.
2. Start the coordinator agent the plan's Roster names, once, in the background, passing on the spawn call the model and the effort its Roster row names where the row names them. Its prompt holds the run book's absolute path, the absolute path of `plan.md`, the plan's Goal line, the Glossary lines for the terms that line uses, the `runbook` command prefix with the script's absolute path written out, and nothing else of the plan's content.

## Advise the coordinator

The coordinator orchestrates and makes no judgment call. Each one reaches you as a message, or, where the session has no tool for messages between agents, as a report that opens on its questions. Answer such a report as below, then resume the same coordinator with the answers.

- Answer each question from the plan, what `runbook handover` printed, and what you hold. Send each answer by message.
- Open a worker file or a subplan only when a question names it, by the first arm that fits.

  ```text
  a question names run-book files
    | it names one file
        = read that file with `runbook read --runbook [the run book]
          --file [its path inside the run book]`, adding `--section [the
          heading]` where the question names a heading
    | it names two or more files, or a subplan's run book
        = start one delegate on the question and those paths, which returns
          the answer with the path and line each part of it rests on
  ```

- Put each question it marks as a person's to settle to the user in an asking call, as the skill's "Asking the user" section directs, and send the user's answer on word for word.
- Where an answer changes a contract or the plan's text, send the changed statement in full. The coordinator writes it into `plan.md` and sends it to each worker it binds.
- Give each act the plan's Finish leaves to whoever started the coordinator to a delegate of your own, with the Finish line as its task, and relay its report with each commit it made.
- Relay the coordinator's reports to the user. Show its final report with each landing record it carries: the worker, the range from base SHA to landed SHA, and the command that shows that worker's change.
- Leave every file the plan covers to the coordinator, its workers, and the delegates above.

Your part ends when the coordinator's final report has reached the user and each Finish act given to you has reported.
