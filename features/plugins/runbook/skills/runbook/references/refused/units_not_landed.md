# `units_not_landed`

`units` lists each unit that has no landing, and `workers` each researcher that still reads running or blocked.

```text
reader
  | a session that works the plan itself = record your own landing of each unit in `units` with `unit land` -> run the call again
  | otherwise = wait for the report of the worker that holds each unit in `units`, and of each researcher in `workers`
```
