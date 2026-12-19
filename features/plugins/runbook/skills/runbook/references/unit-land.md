# `unit land`

For every `unit land` call, optimize for one landing record per unit, made from the SHAs its worker's report gave.

## Call

```bash
runbook unit land --runbook [rb] <<'JSON'
{"unit": "[the unit's name, from its unit line]",
 "base": "[the base SHA the report gives]",
 "landed": "[the SHA of that unit line]",
 "branch": "[the branch the report names; leave the field out where it names none]",
 "rebase": "[none | clean | resolved; leave the field out where the report states no rebase outcome]",
 "resolved_files": ["[each file the report names as resolved; leave the field out where rebase is anything but resolved]"]}
JSON
```

## Fill

- Make one call for each `unit` line of the report, with the base SHA of its base line.
- Where the report gives no base SHA, send your caller the report's first line as a question under the caller's mark, and send the worker no message, since it has ended.

## Response

- Keep `landing` for your report.
- On `"ok": true`, make no further read of the trunk for the landed SHA.

## Refused

Each file below is in the directory this file is in.

- `run_not_live` -> read `refused/run_not_live.md`
- `record_missing` -> read `refused/record_missing.md`
- `unit_has_units` -> read `refused/unit_has_units.md`
- `already_landed` -> read `refused/already_landed.md`
- `no_repository` -> read `refused/no_repository.md`
- `commit_unknown` -> read `refused/commit_unknown.md`
- `no_trunk` -> read `refused/no_trunk.md`
- `not_on_trunk` -> read `refused/not_on_trunk.md`
- `base_not_ancestor` -> read `refused/base_not_ancestor.md`
