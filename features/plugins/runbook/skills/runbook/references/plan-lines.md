# Lines every plan keeps

These lines hold for a plan of either form. Follow them through the whole write pass.

## The reader

- Write to the executor directly, as "you".
- Hold the executor as a fresh instance holding only the plan file's content, with none of the conversation, the names it coined, or what planning learned.
- Define in the plan's Glossary each term, label, abbreviation, and piece of context the executor needs and the rest of the plan leaves unexplained.
- State in the plan each fact the executor acts on, beside the unit it binds and with its source, or name the file that holds it by absolute path.
- Name once the absolute root that relative paths resolve against.
- State the run book's absolute path in the Glossary, so no reader derives it from another path.
- Address each role by its relation to the reader, "whoever started you" and "each agent you start", so the text reads the same in a plan a person approves and in a subplan.
- Cite code by symbol, with a line number only as a hint, since edits made in parallel move lines.
- Cite each document the plan names as binding by section, in place of copying it. Where the two disagree, the plan binds.

## The work

- Write the Goal and the Target outcomes from the confirmed intent and story lines, each story word for word.
- Give each removal its own entry.
- Keep a check only where it catches a break that would otherwise ship.
- Name each way a check could pass with its defect present, and what closes it.
- Add review rounds, fix slices, and per-case logs only where the user asks for them.

## Landing and shipping

A plan keeps two acts apart.

- Landing is a unit's work reaching a local branch, the trunk included. Plan each unit to land as soon as its own check passes. A deploy, CI, a review, and another unit's checks each leave every landing free to go ahead.
- Shipping is the push, the pull request, and the deploy. Plan it last, as a step of its own, run on the user's permission. A session boundary, an outside gate, and a deploy order each hold back shipping alone.
- Where one piece of work must ship after another's deploy, land both at once, and put only the later one's shipping behind the deploy.
- Write a push, a pull request, or a deploy into the plan's finish only where the user permitted it, citing that permission beside the step.

## The landing record

Landing stays immediate, and a person reviews each change afterwards from its landing record. A landing record holds the worker, the base SHA its work started from, the landed SHA, the range between them, and the command that shows the change. A branch and a rebase outcome appear in it only where the setup gives them.

- In a plan with workers, plan each worker's final report to carry its base SHA and its landed SHA, so that whoever runs the plan records the landing with `runbook land --runbook [the run book] --worker [the worker's Roster name] --base [the base SHA] --landed [the landed SHA]`. The command prints the record, with its range and its diff command computed. It exits 1 and records nothing where the landed SHA is off the trunk or the base SHA is no ancestor of the landed SHA.
- Plan the finish to report one landing record per worker, each with the diff command the record holds, so the reader of the report runs one command per worker to see that worker's whole change.
- In a plan the session works alone, plan the finish to report the base SHA, the landed SHA, and the command that shows the change between them.

## The page

Write the plan as a document its reader scans before reading: each header a label, one idea per bullet.
