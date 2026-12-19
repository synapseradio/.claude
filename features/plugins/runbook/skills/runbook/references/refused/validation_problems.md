# `validation_problems`

`problems` lists each defect as one object: its `code`, and the fields that name what the defect is about.

Each file path below starts at the directory one level above this file.

For each problem, take the arm of its `code`. Then run the refused call again.

```text
code
  | `plan_field_missing` = set `field` with `plan set`
  | `record_field_missing` = set `field` on the record `id` with `record set`
  | `worker_field_missing` = store `worker` again with `worker set`, `field` filled
  | `unit_without_worker` or `unit_in_several_workers` = store the workers again with `worker set` so that one worker holds `unit`
  | `owns_outside_parent` = set `owns` on `unit` with `record set` so that `path` lies inside what its parent owns, or widen the parent's `owns`
  | `worker_waits_on_other` = store the workers again so that `unit` goes to a worker that starts after `waits_on` lands, or to the worker that holds `waits_on`
  | `wave_steps_missing` or `wave_steps_unknown` = run `waves` -> set the plan's `waves` field with one entry per wave of the order it returns
  | `consumer_unknown` = store `worker` again with `consumed_by` naming a unit record
  | `session_unit_unknown` or `unit_without_session` = set the plan's `sessions` field so that each unit sits in one session
  | `repository_block_missing` = add an entry for `root` to the plan's `repositories` field
  | `waves_problem` = read `refused/waves_problems.md` -> act on `problem`
  | `wave_paths_overlap` = read `waves.md` -> sort `path` as a hotspot
  | `isolation_unnamed` = `pass move` to `gather` -> take its isolation step
```
