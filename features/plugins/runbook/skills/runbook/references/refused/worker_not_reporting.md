# `worker_not_reporting`

`worker` names the worker, and `status` is what it reads, or `not_spawned`.

```text
status
  | `not_spawned` = record the spawn with `worker spawn` -> run the report again
  | otherwise = the report stands recorded: carry on
```
