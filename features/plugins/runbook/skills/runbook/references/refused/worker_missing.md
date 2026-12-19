# `worker_missing`

`worker` is the name the call gave, which matches no stored worker, or for an answer no stored researcher.

```text
reader
  | a planner or an advisor = run `status` -> take the name from `workers` -> run the call again
  | a coordinator = send your caller the call and the response, whole, as a question under the caller's mark -> carry on with every step that does not rest on it
  | a worker or a researcher = copy the name from your prompt, exactly -> run the call again -> where the reason repeats, report `blocked:` with the response
```
