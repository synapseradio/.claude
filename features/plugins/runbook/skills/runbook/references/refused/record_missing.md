# `record_missing`

`id` is the id or the unit's name the call gave, which matches no record of the kind the field takes.

```text
reader
  | a worker, which runs no `record list` = copy the unit's name from the `holds` list `worker read` returned -> run the call again -> where the reason repeats, report `blocked:` with the response
  | otherwise = run `record list` -> take the id or the unit's name as it stands there -> run the call again
```
