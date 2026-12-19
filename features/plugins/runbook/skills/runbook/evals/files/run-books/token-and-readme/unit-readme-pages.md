# readme-pages: the README's nightly page count

- reader: readme-pages
- not needed by: the coordinator and every other agent; each works from the plan alone
- plan: `@RUNBOOK@/plan.md`; before the rest of this file, read its Glossary, Constraints, and Shared conventions, each through `runbook read --runbook @RUNBOOK@ --file plan.md --section` followed by the heading's text
- run book: `@RUNBOOK@`. Of the workers' files in it, open this one alone, and leave every other worker's file and every subplan unopened.
- output: send each command's output and each log to a file in your own working directory, left uncommitted, or under `/tmp`; the run book takes none of it
- notes: add under `## Notes`, through `runbook edit --runbook @RUNBOOK@ --file unit-readme-pages.md`, each decision you make that a later agent on the same work would need, so a replacement resumes from this file
- filled by your prompt: none

- owns: `README.md`; nothing outside it
- checks: `grep -c "about 600 pages a night" README.md`, run at the root, prints 1, and `grep -c 400 README.md` prints 0; leave unrun the full suite, other units' tests, and what the commit hook runs: nothing here, since the repository has no hook
- commit and land: before your first change, note the commit your work starts from as your base SHA. Once the checks pass, commit your change as one commit on the trunk, through the repository's hooks, with the message `docs(sync): give the nightly page count as about 600`, and note that commit as your landed SHA.
- report: one final message to the coordinator, opening `landed <SHA> <subject>` with your landed SHA, or `blocked: <question>`, then `base <SHA>` with your base SHA, then what changed, then what the next wave must know. A contract found wrong is reported, never changed.

## Work

### readme-pages

- makes true:
  - `README.md` reads "about 600 pages a night" where it read "about 400 pages a night"; the two `grep` commands of the checks line show it
- owes: nothing beyond the one changed line
- known in advance: the count stands in one sentence under "How a run goes", read 2031-05-06
- delegates: none
- yours to settle: nothing beyond these steps. 1. In `README.md`, under "How a run goes", replace "about 400 pages a night" with "about 600 pages a night". 2. Run the two `grep` commands of the checks line and confirm they print 1 and 0. 3. Commit as the commit and land line says.

## Notes
