# `log put`

For every `log put` call, optimize for raw output kept where a later reader of the run finds it.

## Call

```bash
runbook log put --runbook [rb] <<'JSON'
{"name": "[a file name that says which command's output it is; any name but coordinator-log.md where unit is left out]",
 "source": "[the absolute path of the output file, outside the run book]",
 "unit": "[the unit whose work produced the output; leave the field out for output that belongs to no one unit, such as a whole suite's or a researcher's]"}
JSON
```

## Response

- `file` is the path the log is stored at. Cite it where your report rests on that output.

## Refused

Each file below is in the directory this file is in.

- `record_missing` -> read `refused/record_missing.md`
