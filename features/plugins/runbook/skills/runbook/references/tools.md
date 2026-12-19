# `tools`

For every `tools` call, optimize for one call per repository the plan changes.

## Call

```bash
runbook tools --runbook [rb] <<'JSON'
{"path": "[an absolute path inside the repository]"}
JSON
```

## Response

- `repository.root` and `repository.trunk` are that repository's root and trunk.
- Where `repository.trunk_source` is anything but `origin/HEAD`, add a must-verify record for the trunk.
- `tools` lists the ids of that repository's tool records.

## Refused

This command returns no reason of its own.
