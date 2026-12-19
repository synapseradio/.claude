# Verify

For every verify pass, optimize for a plan that reads right to an executor holding only its data, on sources that are still current.

Entered: the write pass ends.

## Steps

Act in this order. Each file a step names is in this directory; read it whole before you take that step.

1. Have each source a known record cites read again at the head of the branch the work builds on, and each open branch and pull request listed that changes a path a unit record owns, each by `delegate-question.md`. Bring each known record's read date up to the reread with `record set`.
2. Run `status` and read `worked_by`.
3. Read the plan as its executor would, holding nothing else: run `plan read` and `record list`, and where `worked_by` is `coordinator` run `worker read` for each worker and `unit read` for each unit it holds. Test each of these on what they return.
   - Each story record matches what the user confirmed, and its subject is a person, by `story-form.md`.
   - Each contract the change meets is stated in full.
   - Each field holds something the executor acts on, two or more agents rely on, or the approval rests on.
4. Read each file below whose condition holds, and test each check it lists.

   ```text
   worked_by is coordinator
       = verify-units.md and verify-workers.md
   the isolation size record names a mechanism
       = verify-lanes.md
   the repos size record answers several
       = verify-repositories.md
   the sessions size record answers several
       = verify-sessions.md
   ```

5. Run `validate`.

## Next

Take the first arm that fits.

```text
next
  | a reread source differs from its known record, or an open branch or
    pull request changes a path a unit record owns
      = drop each such known record and add a must-verify record in its
        place -> pass move to gather
  | a check that a file of step 4 lists under Back to gather fails
      = pass move to gather
  | a test of step 3 fails, or a check that a file of step 4 lists under
    Back to write fails
      = pass move to write
  | otherwise
      = pass move to exit
```
