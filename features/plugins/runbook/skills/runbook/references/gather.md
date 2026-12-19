# Gather

For every gather pass, optimize for records that hold everything a read can settle before the plan is written: each tool found, each unknown checked, each unit cut by topic, and each check the plan will name run once.

Entered: the size pass ends, or a later pass sends planning here.

## Steps

Act in this order. Each file a step names is in this directory; read it whole before you take that step.

1. Run `record list`. Where the repos size record answers `several`, read `gather-repositories.md`. Where the sessions size record answers `several`, read `gather-sessions.md`. Follow each through this pass.
2. Find the tools. Run `tools` once per repository the plan changes. Then read your own tool, skill, and agent lists for a tracker, a memory store, a skill that simplifies changed code, and a coordinator agent, which is one whose description claims running an approved plan. Add a tool record for each one found, with `record add`. Where a tool record has a job other than `asking`, read `gather-tools.md`.
3. Settle what is unchecked. For each must-verify record that reads open, run its check by `delegate-question.md`, then set the record to checked with what the check showed, with `record set`. For each assumed record, run the read that settles it by `delegate-question.md`, then drop the record with `record drop` and add the known record its result gives.
4. Cut the units. Read `gather-units.md` and take its steps.
5. With two or more unit records, run `waves`.
6. Run `status` and read `worked_by`. Take the value as it prints: `session` says the session that holds the approval works the plan, and `coordinator` says a coordinator runs the plan's workers. Where it reads `coordinator`, read `gather-workers.md`.
7. Add the isolation size record by the first arm that fits. A source names a mechanism where it says how this setup keeps two workers' changes apart.

   ```text
   isolation
     | waves answered a widest of 2 or more, and a tool record, a skill in
       your skill list, or the repository's own instructions names what
       gives workers here the isolation guarantee
         = answer: that mechanism, by the name its source gives it -> read
           gather-lanes.md
     | waves answered a widest of 2 or more
         = add a must-determine record that asks how this setup keeps two
           workers' changes apart, with waits between units until widest is
           1 as its other option -> leave this size record to the ask pass
     | otherwise
         = answer: one-at-a-time
   ```

8. Run each check the plan will name once, on the branch the work builds on, each by `delegate-question.md`. Add a known record with each result.

## Next

Take the first arm that fits.

```text
next
  | a unit record owns a path in a repository the repos size record leaves
    out
      = pass move to size
  | a known record added in this pass names an event outside the session
    that the work waits on, and the sessions size record answers one
      = pass move to size
  | otherwise
      = pass move to settle
```
