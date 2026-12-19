# `open`

For every `open` call, optimize for one run book per plan, under a name that says the work.

## Call

```bash
runbook open <<'JSON'
{"name": "[a few words that name the work, lowercase, joined by hyphens]",
 "directory": "[an absolute path inside the repository the work changes]",
 "home_template": "[the home template the entry file gives, as it stands there]",
 "plugin_data": "[the plugin data directory the entry file gives]"}
JSON
```

## Fill

- Copy `home_template` and `plugin_data` from the entry file.
- Hold a value there that still holds `${`, a dollar sign before a brace, as left unfilled, and leave that field out.

## Response

- `runbook` is `[rb]`. Use it in every later call.
- `created` false says the run book existed before this call. Run `status` and carry on at the pass it names.

## Refused

This command returns no reason of its own.
