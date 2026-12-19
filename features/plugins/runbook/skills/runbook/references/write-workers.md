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

Write every other field of a worker first, and complete the records of its units. Then choose its pair from those fields and records, by the first arm that fits. A pair the user named for a worker stands as named.

```text
kind of work
  | it asks for a cause, a choice among approaches, or a verdict
      = judgment work
  | it asks for code or config whose text it leaves the worker to write
      = build work
  | everything the result will say or change is in the object, the records,
    or material they name
      = stated work
  | otherwise
      = judgment work

stated work
  | it asks for one lookup, one command's output, or one spelled-out edit
      = haiku low
  | the result must carry a quote or a citation for each item, or match a
    format part by part
      = haiku high
  | otherwise
      = haiku medium

build work
  | it names the files to change and one check to pass
      = sonnet medium
  | otherwise
      = opus low

judgment work
  | it lists the points the verdict is scored on
      = sonnet high
  | otherwise
      = opus medium
```

Store no pair for the coordinator: whoever starts it passes a fixed one, as `hand-over.md` states.

Set effort as the one control for how much a worker thinks, and keep words about thinking out of every field.

Once the pair is chosen, bring each unit record the worker holds up to the arm for its model.

```text
worker's model
  | haiku
      = the record states every step in order as numbered steps: every
        path, the exact change, the command to run, and the output to
        return. Its settle reads: nothing beyond the steps
  | sonnet
      = the record states the behaviors with their checks, the contracts by
        name, the owned paths, the kinds of output owed, and the facts
        known in advance. Its settle holds test cases, internals, the order
        of work, and the edge cases the contracts imply
  | opus or fable
      = the record states the problem, the constraints, the contracts at
        its edge, the decisions made, the check that shows it done, and
        which parts warrant delegates of its own. Its settle holds the
        approach, the design inside its boundary, and everything the sonnet
        arm lists
```

- Where a unit needs more than its arm to be buildable, fix a missing contract or split the unit.
- Give a unit to haiku only where every step can be written now.
- A question inside one unit's owned paths, where a check catches a wrong answer, goes in that unit's `settle`.

## Units and waves

A worker works every unit it holds before it reports, and it starts in the wave of the earliest of them. Give one worker units of two or more waves only where each of the later ones waits on no unit another worker holds.
