# Exit

For every exit pass, optimize for a plan that reaches its approver as an exact copy, once everything it waits on is back.

Entered: the verify pass ends with every check passing.

## Steps

1. Take the first arm that fits.

   ```text
   exit
     | another agent started you, and no delegate you started still runs
         = run validate -> once it answers with ok true, send whoever
           started you the run book's absolute path, the plan's goal, each
           contract at the plan's edge by name, and each question still
           open, by message where your tool list holds a message tool and
           as your output otherwise -> stop, with plan mode and
           ExitPlanMode left to the session's main agent
     | a delegate you started still runs
         = store the wait with wait set -> wait for it to return -> write
           what it returned into the records -> take this guard again
     | otherwise
         = run publish
   ```

## Through the pass

Ask for a plan's approval only through ExitPlanMode.

## Next

Take the first arm that fits what ExitPlanMode returned.

```text
return
  | a rejection whose feedback changes the intent record or a story record
      = pass move to align
  | any other rejection
      = pass move to settle, with the feedback as the unknowns it raises
  | approval
      = run approve
```
