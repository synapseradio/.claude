# `wave end`

For every `wave end` call, optimize for a wave closed only once each of its units has a landing record.

## Call

```bash
runbook wave end --runbook [rb] <<'JSON'
{"wave": [the number of the wave now running, as a bare number]}
JSON
```

## Response

- `run` `running` with `wave` says start that wave.
- `run` `finishing` says go to the Finishing part of your own instructions.

## Refused

Each file below is in the directory this file is in.

- `run_not_running` -> read `refused/run_not_running.md`
- `wave_mismatch` -> read `refused/wave_mismatch.md`
- `units_not_landed` -> read `refused/units_not_landed.md`
