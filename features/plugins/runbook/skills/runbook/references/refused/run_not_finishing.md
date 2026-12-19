# `run_not_finishing`

`run` is the run's state, with `wave` while it reads `running`.

```text
run
  | `running` = close each remaining wave by its end condition
  | otherwise = report the run's state under Undone
```
