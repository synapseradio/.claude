# Write: workers

Read in the write pass where `status` gives `worked_by` as `coordinator`, at the step that stores the workers.

Uses the terms of `gather-workers.md`; read it where you do not hold it.

For every worker you store, optimize for an object its one reader can start from, holding it, its units' records, and its prompt.

## Terms

- pair: one model at one effort level

## The worker object

- Store one object per worker and per researcher, each for one reader.
- Write the object so its reader can start holding it, the records of the units it holds, and its prompt, with nothing else.
- Keep out of it everything the coordinator needs and everything another worker needs; each of those goes in the plan's fields.
- Cite each contract by name, and restate none, so a changed contract changes one record.
- Leave each value only the run can supply as an angle-bracketed placeholder, and name in the wave's steps the step that fills it.
- A contract only one unit meets, such as a boundary with code the plan leaves alone, is stated in full in its contract record like any other, and that unit's record names it among the contracts it consumes.

## What a reader reads whole

- An input one unit's worker reads whole goes in with `context put` on that unit.
- An input a researcher reads whole, such as a list it works through, goes in with `document put`, and its `question` names it.

## The pair for each worker

Write every other field of a worker first, and complete the records of its units. Then choose its pair by `choosing-models.md` in the directory this file is in, read whole before your first choice.

Record each pair the user named, for a worker or for the coordinator, with `record add`: kind `decision`, `source` `said`, `text` naming the agent, the model, and the effort, and `where` the user's message. An agent that reads the run book later finds the user's choice there.

Store no pair for the coordinator; `hand-over.md` states the one it starts on.

Set effort as the one control for how much a worker thinks, and keep words about thinking out of every field.

Once the pair is chosen, bring each unit record the worker holds up to what the table under "What to put in the prompt" in `choosing-models.md` gives its model. The record's `settle` holds what the table lets that model decide. For a worker on haiku, `settle` holds the steps instead, numbered and in order.

- Where a unit needs more than the table tells its model to be buildable, fix a missing contract or split the unit.
- A question inside one unit's owned paths, where a check catches a wrong answer, goes in that unit's `settle`.

## Units and waves

A worker works every unit it holds before it reports, and it starts in the wave of the earliest of them. Give one worker units of two or more waves only where each of the later ones waits on no unit another worker holds.
