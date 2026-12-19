# Delegate a mission

For every piece of side work or pre-foundational work, optimize for work that lands apart from planning and stands in the records when it reports.

Entered: `sort-request.md` hands on pre-foundational work or side work, with the side record added for it.

Take the first arm that fits.

```text
mission
  | it changes two or more repositories, or it holds two or more topics
      = one mission for each repository or topic, each under a side record
        of its own, each by this guard
  | your tool list holds no spawning tool
      = do the work yourself by what step 1 states -> step 4
  | otherwise
      = steps 1 to 4
```

## Steps

1. Write the mission: what it makes true, the paths it may change, the check that shows it done, where it lands, and the report it sends. Pre-foundational work lands on the branch the plan builds on. Side work lands apart from it. Give each mission paths that no other running mission changes. Its report opens `landed <SHA> <subject>` or `blocked: <question>`, then `base <SHA>`.
2. Start one fresh delegate on it, in the background, on the smallest model your spawning tool offers wherever every step it takes is written in its prompt, and otherwise on the model you run on.
3. Store the wait with `wait set`, as a wait on the mission's side record, and carry on at the pass in progress with every step that rests on nothing the mission changes.
4. On its report, show the report's first line, and take the first arm that fits.

   ```text
   report
     | it opens landed
         = set the side record to landed with its commit, with record set
           -> for pre-foundational work, add a known record with the SHA
           and what now exists, and drop each known record read from the
           paths it changed, adding a must-verify record in its place
     | it opens blocked:
         = change the side record's text to carry the question, with
           record set -> put the question to whoever started you, by
           asking.md -> start a fresh delegate on the same mission, with
           the answer in its prompt -> step 3
   ```

Ends: the mission's report stands in the records.

Next: the pass in progress.
