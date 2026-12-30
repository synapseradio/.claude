# Delegate a unit

For every unit whose own units a delegate cuts, optimize for inner units that stay inside the unit's owned paths and meet the rest of the plan only through the contracts at its edge.

Entered: `gather-units.md` names a unit that takes units of its own, and cutting them needs reads you have not made.

## Terms

- holding unit: a unit record that other unit records name as `parent`
- edge: the contracts a holding unit provides and consumes

Take the first arm that fits.

```text
cut
  | your tool list holds no spawning tool, or you hold what the cut needs
      = cut the inner units yourself, adding each with record add with its
        parent set
  | otherwise
      = steps 1 to 5
```

## Steps

1. Add the holding unit's record, with what it changes and what it owns, and a contract record for each boundary at its edge, with `record add`. Fix each contract a read settles.
2. Store the wait with `wait set`, as a wait on a delegate.
3. Start one delegate per holding unit, all in one message, each with the prompt below and the model and effort you choose by `choosing-models.md` in the directory this file is in. Carry on with your own pass while they are out.
4. On each report, run `record list`. Once no delegate is out, run `wait clear`.
5. Run `waves`.

## The delegate's prompt

The prompt holds the run book's absolute path, the command prefix in full, the absolute path of the directory this file is in, the holding unit's name, and these lines.

```text
Read calls.md, record-add.md, and gather-units.md in that directory. Cut the unit named above into units, and add each with record add, with parent set to that unit and owns inside what it owns. Add a contract record for each boundary between them, a known record for each fact you cite, and a must-verify or must-determine record for each unknown. Change no record you did not add, and run no pass move. Report the names you added and each record you left open.
```

Where a delegate ended without its report, start a fresh one with the same prompt and this line added.

```text
Units of this unit may already be recorded; run record list and add only what is missing.
```

After two such starts for one holding unit, cut the rest yourself.

An inner unit may hold units in turn; take the same steps at each depth.

Ends: each holding unit's inner units stand in the records, and no delegate is out.

Next: the step that sent you here.
