# Example: a lean plan

A one-file bug fix. The request holds one topic, so the gather pass cut one unit record, and `runbook status` reported `worked_by` as `session` and `form` as `lean`. `runbook plan new` then wrote the lean template into `plan.md` with the Run line, the run book's path, and the `runbook` prefix filled, and the write pass filled the rest. The run book holds no worker file, and the session that holds the approved plan works it itself.

The plan still carries every part of the lean form: a user story, the boundary the fix must keep, a test written first, the state of the checks before work, and a check for the story's "Done when". The machine had a justfile and a commit hook, so the plan names a recipe and the hook in place of raw commands. The run-book home was set to `{home}/plans/{project}/{plan}.runbook`, so `runbook init --plan-name export-due-dates-utc`, run inside the repository at `~/code/ledger`, created the run book at `~/plans/ledger/export-due-dates-utc.runbook`. The plugin was installed at `~/plugins/runbook`. `runbook plan new` writes each of those paths in full; this example writes the home directory as `~`.

**Example 1:**

Input: "Invoices exported by our Auckland office show due dates a day off from the ones Los Angeles exports. Plan a fix."

Output, the plan at `~/plans/ledger/export-due-dates-utc.runbook/plan.md`, which `runbook lint` passes and `runbook publish` copies unchanged to the plan-mode file:

````markdown
# Export invoice due dates in UTC, for accountants reconciling across offices

Goal: `ledger export` writes every due date as a UTC calendar date, whatever timezone the machine is in.

Run: you work this plan yourself, from this text alone, and start no coordinator. You may be a fresh session holding none of the conversation that planned it; everything the work needs is below or in a file named below.

## Glossary

- root: `~/code/ledger`; every relative path below resolves against it
- branch: `fix-export-utc`, created from `main` in the working tree at the root
- run book: `~/plans/ledger/export-due-dates-utc.runbook`. It holds this plan as `plan.md`, which is the one place the plan changes. Read it with `runbook read` and change it with `runbook edit`. Send command output to a file under the root, left uncommitted, or under `/tmp`. The run book sits outside every commit.
- `runbook`: the command prefix `uv run --python 3.15 --no-project ~/plugins/runbook/skills/runbook/scripts/runbook.py`. Every `runbook` command in this plan is this prefix, then the command.
- export: the `ledger export --format csv` command, which writes one row per invoice
- due date: the `due_on` column, a calendar date with no time

## Target outcomes

- As an accountant reconciling invoices exported by a colleague in another office, when the two offices sit on different sides of midnight UTC, I want each due date to match the date on the invoice itself, so that I stop chasing invoices that only look a day overdue.
  - Done when: `TZ=Pacific/Auckland just export-sample` and `TZ=America/Los_Angeles just export-sample` print the same `due_on` for invoice `INV-1042`: `2031-03-01`.

## Boundaries

- `formatDueDate`, in `src/export/dates.ts`, stays as it is; relied on by `src/export/csv.ts` and `src/export/pdf.ts`

  ```ts
  export function formatDueDate(due: Date): string // "YYYY-MM-DD"
  ```

- The CSV column order and header names, in `src/export/csv.ts`, stay as they are; relied on by `tests/export/csv.snapshot.test.ts`, which pins them

## Work

You make this change yourself, as one commit.

| path | symbol | change |
| --- | --- | --- |
| `src/export/dates.ts` | `formatDueDate` | build the string from the UTC getters in place of the local-time getters |
| `tests/export/dates.test.ts` | `formatDueDate` cases | cover a midnight-UTC date read in a timezone behind UTC and in one ahead of it |

- known in advance: `src/export/pdf.ts` calls `formatDueDate` too, so the PDF export's dates change with this fix; `tests/export/pdf.test.ts` holds no date assertion, read 2031-02-11. No skill to load.
- test first: `2031-03-01T00:00:00Z` under `TZ=America/Los_Angeles` fails before the change with `2031-02-28`, since local time there is still the day before. The remaining cases are yours to settle.
- check: `just test tests/export/dates.test.ts` passes. It catches a getter left in local time. Leave unrun `just test` and the formatter and type checker, which the commit hook runs.
- commit: note the commit the branch starts from as your base SHA, then `git commit -m 'fix(export): format due dates in UTC' -- src/export/dates.ts tests/export/dates.test.ts`, through the pre-commit hook, which runs the formatter and the type checker. Report the base SHA, the new commit's SHA, and `git diff` over the range between them, which shows the whole change.

## Constraints

- `formatDueDate` keeps its signature and its output format.
- Leave `formatTimestamp` in the same file alone; it prints local time on purpose, for the on-screen receipt.
- A push waits for a person's word.

## Verification

- before the work: `just test` passed on `main` at `4c1d2ab`, run 2031-02-11.
- `TZ=Pacific/Auckland just export-sample` and `TZ=America/Los_Angeles just export-sample` both print `2031-03-01` for `INV-1042`. The sample holds only midnight-UTC dates, so this could pass with a defect in dates that carry a time; the new unit cases close that.
- `just test`, once, after the commit: every suite passes.
- Left to a person: open one exported CSV from each office beside its invoices and confirm the `due_on` column matches the printed due dates.
````
