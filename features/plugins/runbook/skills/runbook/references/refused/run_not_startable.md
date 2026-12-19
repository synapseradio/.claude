# `run_not_startable`

`run` is the run's state, which is other than `not_started`.

```text
run
  | `running` or `finishing` = an agent before you opened this run: run `status` -> carry on from the wave and each worker's status that its `run` field holds
  | otherwise = return at once, reporting `run` and the response
```
