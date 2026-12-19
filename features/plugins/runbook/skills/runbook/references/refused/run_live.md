# `run_live`

`run` is the run's state, `running` or `finishing`: a run is open.

Each file path below starts at the directory one level above this file.

Ask the user, by `asking.md`, whether to stop the run.

```text
answer
  | yes = have the run stopped with `run stop`, by a message to the coordinator where one runs and by your own call where none does -> run `reopen` again
  | no = hold the request until the run ends
```
