# `gate_unmet`

`unmet` names each condition that failed, `records` holds the id of each record a failed condition names, and `problems` holds the validation or the waves problems where one of those conditions failed.

Each file path below starts at the directory one level above this file.

For each name in `unmet`, take its arm. Then run the move again.

```text
unmet name
  | `no_confirmed_intent` = take the asking steps of `align.md`
  | `no_story` = add a story record by `story-form.md`
  | `size_unanswered` = answer each question in `records` by the guard of `size.md`
  | `assumed_remains` = settle each record in `records` by the settling step of `gather.md`
  | `must_verify_open`, in the gather pass = run each record's check
  | `must_verify_open`, in the settle pass = `pass move` to `gather`
  | `must_verify_open`, in the ask pass = `pass move` to `settle` -> take its Next guard
  | `must_determine_open`, in the ask pass = put each record in `records` to the user
  | `must_determine_open`, in another pass = `pass move` to `ask`
  | `no_unit` = read `gather-units.md` -> cut the units
  | `waves_problems` = read `refused/waves_problems.md` -> act on `problems`
  | `no_open_must_verify` or `no_open_must_determine` = take the Next guard of `settle.md` again, from its next arm
  | `validation_problems` = read `refused/validation_problems.md` -> act on `problems`
```
