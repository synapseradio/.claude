# `publish`

For every `publish` call, optimize for a plan-mode file that holds the rendered plan byte for byte, shown to the user once.

## Call

1. Enter plan mode where it is off. Take the plan-mode file's path from the harness's plan mode message.
2. Run the call:

   ```bash
   runbook publish --runbook [rb] <<'JSON'
   {"plan_mode_file": "[the plan-mode file's absolute path]"}
   JSON
   ```

3. On `"ok": true`, call ExitPlanMode.

```text
harness
  | it refuses the call itself = run `validate` -> read the file at the path `status` gives as `plan` with your file-reading tool -> write every character of it to the plan-mode file with your file-writing tool, in the same order, with nothing added, cut, or reworded -> run the call again
```

Change the plan-mode file by these steps alone. Put every change to the plan in through `plan set`, `record set`, or `worker set`, then run the call again.

## Refused

Each file below is in the directory this file is in.

- `not_at_exit` -> read `refused/not_at_exit.md`
- `open_records` -> read `refused/open_records.md`
- `validation_problems` -> read `refused/validation_problems.md`
