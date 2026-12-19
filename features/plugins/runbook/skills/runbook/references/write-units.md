# Write: units

Read in the write pass where `status` gives `worked_by` as `coordinator`.

Uses the terms of `gather-units.md`; read it where you do not hold it.

For every plan with two or more units, optimize for units stated as what each makes true, against contracts a consumer could paste.

## Contracts

- Each contract record takes `declared_in`, `statement`, `language`, and `data`: the file and unit that own its declaration, its statement in full as code, and what crosses it.
- Each contract that reads open takes `open_detail`: what stays open, which unit closes it, and how that unit tells its consumers.
- State once, in the plan's `constraints`, how a contract changes: a fixed contract changes only after a reopen and a new approval, and whoever builds a unit and finds a contract wrong or insufficient stops that part of the work and reports the conflict, with the change it proposes, before any unit on that contract continues.
- Name in each unit record the contracts it provides and consumes, by the names the contract records carry.
- Put the contracts unit, where there is one, alone in the first wave.

## Units

State each unit as what it makes true, and leave how to whoever builds it.

- `makes_true`: one sentence. A joined unit names each topic it holds.
- `behaviors`: one entry per thing a person or a consuming unit observes once the unit lands, each with the command that shows it. Take each from a story's Done when or from a contract the unit provides. A behavior says what holds, as `a bucket never refills above its capacity`; the inputs and numbers that prove it are a test case, and belong to the worker.
- `owes`: each kind of output the unit owes outright, such as tests, docs, or a migration. A worker builds what its unit names and treats the rest as unasked, so a unit that wants tests says `write the tests for each behavior, red first`, and leaves the cases to the worker.
- `settle`: what the last arm of the place-detail guard leaves to the worker, and each unknown the settle pass left to whoever works the unit.
- `known_in_advance`: the facts the fourth arm of the place-detail guard puts there.
- State an edge case only where a person decided it or a contract fixes it, as a behavior: `an unrecognised theme reads as dark`.

## The whole

- `unchanged_modules` names each module a unit reads or calls and the plan leaves alone, for the module map.
- Plan one full suite run for the whole plan, in the finish, after every unit lands.
