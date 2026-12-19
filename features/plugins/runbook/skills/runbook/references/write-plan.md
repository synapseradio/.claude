# Write: the plan

Read in the write pass of every plan, at the step that sets the plan's fields.

For every plan whose fields you set, optimize for data a fresh executor acts on from its fields alone.

## Which fields

Take `form` as `status` gave it.

- Every plan takes `title`, `goal`, `tooling`, `constraints`, `suite`, and a `glossary` entry for each term, label, and abbreviation a fresh reader lacks.
- A lean plan adds `branch`.
- A brief plan adds `early_stops`, `starting_state`, `perspective`, `task`, and `invitations`.
- Set `contracts_none` only where no contract record exists, from the known record that says what was read.
- Set `read_first` where the plan names a document as binding, and `person_checks` where a check is left to a person.
- A lean plan's one unit record takes `edits`, `test_first`, `check`, `commit`, and `known_in_advance`, and its contract records take `relied_on_by` and `change`.
- Each story record takes its `check`, with each way the check could pass with the defect present and what closes that.

## Lines made for one unit

- A line made for one unit alone that whoever works it must follow, such as how a known kind of conflict resolves or a step to run before a type check, goes in that unit's `further`, under a label that says what the line is.
- A plan arm the settle pass left goes in the `further` of the unit whose work meets the fork, with the act under each result. A fork no one unit meets goes in `invitations`.
- `settle` holds only what the worker decides alone, and `known_in_advance` only facts.

## The reader

- Write to the executor directly, as `you`.
- Hold the executor as a fresh instance that holds only the plan's data, with none of the conversation, the names it coined, or what planning learned.
- State each fact the executor acts on with the unit it binds and with its source, or name the file that holds it by absolute path.
- Address each role by its relation to the reader, as `whoever started you` and `each agent you start`.
- Cite code by symbol, with a line number only as a hint, since edits made in parallel move lines.
- Cite each document the plan names as binding by section, in place of copying it. Where the two disagree, the plan binds.

## The work

- Write `goal` from the confirmed intent record. Change a story only through its record.
- Give each removal its own entry.
- Keep a check only where it catches a break that would otherwise ship.
- Add review rounds, fix slices, and per-case logs only where the user asks for them.

## Landing and shipping

Keep two acts apart.

- Landing is a unit's work reaching a local branch, the trunk included. Plan each unit to land as soon as its own check passes. A deploy, CI, a review, and another unit's checks each leave every landing free to go ahead.
- Shipping is the push, the pull request, and the deploy. Plan it last, as a step of its own, run on the user's permission. A session boundary, an outside gate, and a deploy order each hold back shipping alone.
- Where one piece of work must ship after another's deploy, land both at once, and put only the later one's shipping behind the deploy.
- Write a push, a pull request, or a deploy into the plan's finish only where the user permitted it, citing that permission beside the step.

## The landing record

Landing stays immediate, and a person reviews each change afterwards from its landing record, which `unit land` stores per unit from the commit the work started from and the commit that landed.

- Plan the finish to report one landing record per unit, each with the command that shows its change.
- In a plan the session works alone, plan the finish to report the commit the work started from, the landed commit, and the command that shows the change between them.

## The page

Write each field as text its reader scans before reading, one idea per entry.

## An earlier run book

To see how a filled run book comes out, you may read an earlier run book in the directory that holds `[rb]`, with `status`, `plan read`, and `record list` naming it as the run book. Change nothing there, and copy no name or content from it.
