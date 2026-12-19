# `waves`

For every `waves` call, optimize for a first wave as wide as fixed contracts allow.

- hotspot: a file or function two or more units rewrite

## Call

```bash
runbook waves --runbook [rb]
```

## Response

Act on each field below, and run the call again after each change you make to a record.

- `open_contracts`: fix each contract it names as holding units back. Sort what each unit under `frees` needs from the unit that provides the contract by the guard `wait`.
- `hotspots`: sort each by the guard `hotspot`.
- `waves` and `widest`: leave them to the pass whose step named this call.

Stop when the call answers `"ok": true`, every contract left in `open_contracts` waits on a value the work itself must find, and every hotspot is split or left whole by the guard `hotspot`.

Take the first arm that fits in each guard, and make each change to a record with `record set`.

```text
wait
  | the waiting unit needs the other's interface, to call or implement = fix the contract -> name it in the two unit records as `provides` and `consumes` -> remove the wait
  | it needs the other's real behavior, to pass an integration check = keep the wait -> move that check into a unit that runs after both
  | it needs the same function or region, to rewrite = sort the hotspot
```

Where a consumer's commit needs a declaration to exist, to compile or to pass type checks, choose what supplies it.

```text
declaration
  | three or more units share declarations, or a type checker runs on commit = a contracts unit, which commits every shared declaration and nothing else, sits alone in the first wave, and is named in the `waits` of every unit that needs a declaration
  | only tests need something to call = a local test double that follows the contract, written by the consumer
  | otherwise = a contracts unit
```

```text
hotspot
  | each unit owns a different region of the file, as `path#region` = leave it whole, with those units in one wave
  | each unit changes exactly one function of it, and two or more change the same function = leave it whole -> give each of those units a wait on the one before it, in the order they rewrite the function
  | otherwise = split it by ownership, in the three steps below
```

1. Move each unit's logic into a file of its own, behind a fixed contract. These module units own different files and consume only contracts.
2. Give the hotspot to one integrator unit. It owns the file whole and waits on every module unit.
3. Split the tests the same way: each module unit owns its module's test file, and the integrator unit owns the tests of the hotspot.

Keep two units left in sequence as two units.
Where the isolation size record answers `one-at-a-time`, place first the unit the most units wait on.

## Refused

Each file below is in the directory this file is in.

- `no_unit` -> read `refused/no_unit.md`
- `waves_problems` -> read `refused/waves_problems.md`
