# `context_missing`

`unit` and `name` say which context file the call asked for, which that unit does not hold.

Take the file's name from the `context` list that `unit read` of that unit returns -> run the call again.

Where the list lacks the file, the work that hands it on has not landed.

```text
reader
  | a worker = wait for the coordinator's message that the unit landed
  | otherwise = report it to whoever started you
```
