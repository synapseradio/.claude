# `stage_closed`

`stage` is the run book's stage, `approved`: the plan stands as somebody approved it, and the call would change it.

Each file path below starts at the directory one level above this file.

```text
reader
  | a planner holding a request to change the plan = read `sort-request.md`
  | a coordinator = send the change up to your caller under the caller's mark -> change nothing
  | a session that works the plan itself = put the change to the user by `asking.md` -> on a yes, read `sort-request.md`
```
