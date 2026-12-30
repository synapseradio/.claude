# Advise

For every question a running coordinator sends up, optimize for an answer from the plan, sent by message, with a person's questions put to the person.

Entered: `hand-over.md` started the coordinator, and you are its advisor.

The coordinator orchestrates and makes no judgment call. Each one reaches you as a message, or, where the session has no tool for messages between agents, as a report that opens on its questions.

## Each question

Take the first arm that fits.

```text
question
  | the coordinator marks it as a person's to settle
      = put it to the user, by asking.md -> send the user's answer on word
        for word
  | its answer would change a contract or any other record
      = the run ends first: tell the coordinator to stop the run, or run
        run stop yourself where no coordinator runs -> read
        sort-request.md, which reopens the plan for the change and a new
        approval
  | it names a worker or a unit
      = run worker read for that worker and unit read for that unit ->
        answer from what they return
  | otherwise
      = answer from the plan, the documents hand-over.md had you read, and
        what you hold
```

- Send each answer by message.
- Store an answer that binds a unit's work on that unit with `unit note`, the question with it.
- Where the coordinator returned a report that opens on its questions, answer them, and start a fresh coordinator with the prompt of `hand-over.md` step 4 followed by the answers. It carries on from what `status` shows.

## Through the run

- Give each act the plan's finish leaves to whoever started the coordinator to a delegate of your own, with that act as its task and its model and effort chosen by `choosing-models.md` in the directory this file is in, and relay its report with each commit it made.
- Relay the coordinator's reports to the user. Show its final report with each landing record it carries: the unit, its worker, the range from base SHA to landed SHA, and the command that shows the change.
- Leave every file the plan covers to the coordinator, its workers, and the delegates above.
- Where the user asks for something other than an answer, read `sort-request.md`.

Ends: the coordinator's final report has reached the user, and each finish act given to you has reported.

Next: none; your part is done.
