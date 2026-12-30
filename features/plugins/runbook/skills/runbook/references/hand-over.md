# Hand over

For every approved plan you hold, optimize for work that starts under whoever the run book says works it, before any edit of yours.

Entered: `approve` has just recorded the plan as approved, or you hold an approved plan and none of the conversation that wrote it.

## Terms

- `[refs]`: the directory this file is in

## Steps

Take these steps before any edit of yours.

1. Where you hold only the plan's text, take `[rb]` and the command prefix from its Glossary, and read `calls.md` in `[refs]`. Run `status`, and read `stage`, `worked_by`, and `documents`.
2. Take the first arm that fits.

   ```text
   hand over
     | stage is anything but approved
         = run approve -> take this guard again
     | worked_by is session
         = read work-session.md and follow it; start no coordinator
     | worked_by is coordinator, and your tool list holds a tool that
       starts agents
         = steps 3 and 4
     | otherwise
         = show the user the status response and that this session cannot
           start the plan's agents, and stop
   ```

3. Read each document `status` lists with `document read`. Leave every worker and every unit unread now.
4. Run `plan read`. Start the agent its `coordinator_agent_type` names, once, in the background, on sonnet at medium effort, or on the pair the user named for the coordinator, in this conversation or in a decision record whose `source` is `said` (`record-list.md` in `[refs]`). Pass both on the spawn call. Its prompt holds the run book's absolute path, the command prefix in full, the absolute path of `[refs]`, the plan's `goal`, and nothing else of the plan.

Leave every file the plan covers to the coordinator and its workers from then on.

Ends: the coordinator runs, or `work-session.md` has the plan.

Next: after step 4, read `advise.md`.
