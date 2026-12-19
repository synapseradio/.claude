# `waves_problems`

`problems` lists each defect as one object: its `code`, and the fields that name what the defect is about.

Each file path below starts at the directory one level above this file.

For each problem, take the arm of its `code`. Then run `waves` again.

```text
code
  | `wait_names_no_unit` = set the wait on `unit` to a name `record list` shows, or add the unit it means
  | `contract_not_recorded` = add the contract record `contract` names, or set the unit's `provides` and `consumes` to a recorded name
  | `units_cycle` = turn one wait among `units` into a contract, by the guard `wait` of `waves.md`
  | `path_owned_twice` = sort `path` by the guard `hotspot` of `waves.md`
```
