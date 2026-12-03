# Handing the plan over

Read this when ExitPlanMode returns an approval. Hand the plan over by its Run line, taking the first arm that fits.

```text
hand over
  | the plan ends in a "Run book, to split" part
      = move each of its parts into its run-book file, remove the part from
        the plan, then take the arm below that fits
  | the Run line names a coordinator agent, and you run at the session's top level
      = start that agent once, in the background, at the model and effort the
        plan's Roster names for it, chosen as for any other delegate where the
        plan names none, with a prompt holding the plan file's absolute path, the
        plan's Goal line, the Glossary lines for the terms that line uses,
        and nothing else of the plan's content -> advise it, as below
  | otherwise
      = run the plan yourself, as its executor
```

To advise the coordinator:

- Answer each question it hands up from the plan and what you hold.
- Put each question it marks as a person's to settle to the user in an asking call, as the skill's "Asking the user" section directs.
- Send each answer to it by message.
- Relay its reports to the user.
- Leave every file the plan covers to the coordinator and its workers.
