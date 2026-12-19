# Write

For every write pass, optimize for stored fields an executor acts on holding nothing else.

Entered: the settle pass or the ask pass ends with no must-verify and no must-determine record open, or the verify pass sends planning here.

## Steps

Act in this order. Each file a step names is in this directory; read it whole before you take the next step, and follow it through this pass.

1. Run `status` and read `form` and `worked_by`. Run `record list`.
2. Read `write-plan.md`, and each file below whose condition holds.

   ```text
   worked_by is coordinator
       = write-units.md, write-workers.md, and write-coordination.md
   the isolation size record names a mechanism
       = write-lanes.md
   the repos size record answers several
       = write-repositories.md
   the sessions size record answers several
       = write-sessions.md
   ```

3. Complete the records. Set each story record's check, each contract record's statement, and each unit record's work, with `record set`.
4. Where `worked_by` is `coordinator`, store each worker and each researcher with `worker set`. Store every one of them now, so each agent's material is complete before the run starts.
5. Set the plan's fields with `plan set`.
6. Run `validate`.

## Through the pass

- Put every word an executor needs in a field.
- Write a field whole each time it changes.
- State each thing in the one field that holds it.

## Next

Take the first arm that fits.

```text
next
  | this pass added a must-verify or must-determine record, for an unknown
    or a plan-changing fork that writing met
      = pass move to settle
  | otherwise
      = pass move to verify
```
