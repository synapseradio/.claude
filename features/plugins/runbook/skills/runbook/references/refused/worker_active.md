# `worker_active`

`worker` names the worker, and `status` is what it reads: `running`, `answered`, or `landed`.

Message the agent just started to stop at once and change nothing.

```text
status
  | `landed` = every unit it holds landed before this run: carry on without it
  | otherwise = report the worker's `status` to your caller under the caller's mark
```
