# token-log: the token out of the sync job's log

- reader: token-log
- not needed by: the coordinator and every other agent; each works from the plan alone
- plan: `@RUNBOOK@/plan.md`; before the rest of this file, read its Glossary, Constraints, Shared conventions, and the contracts pages, each through `runbook read --runbook @RUNBOOK@ --file plan.md --section` followed by the heading's text
- run book: `@RUNBOOK@`. Of the workers' files in it, open this one alone, and leave every other worker's file and every subplan unopened.
- output: send each command's output and each log to a file in your own working directory, left uncommitted, or under `/tmp`; the run book takes none of it
- notes: add under `## Notes`, through `runbook edit --runbook @RUNBOOK@ --file unit-token-log.md`, each decision you make that a later agent on the same work would need, so a replacement resumes from this file
- filled by your prompt: none

- owns: `src/sync_job.py`, `tests/test_sync_job.py`; nothing outside them
- checks: `uv run --with pytest pytest tests/test_sync_job.py`, run at the root, passes; leave unrun the full suite, other units' tests, and what the commit hook runs: nothing here, since the repository has no hook
- commit and land: before your first change, note the commit your work starts from as your base SHA. Once the checks pass, commit your change as one commit on the trunk, through the repository's hooks, with the message `fix(sync): keep the courier token out of the request log`, and note that commit as your landed SHA.
- report: one final message to the coordinator, opening `landed <SHA> <subject>` with your landed SHA, or `blocked: <question>`, then `base <SHA>` with your base SHA, then what changed, then what the next wave must know. A contract found wrong is reported, never changed.

## Work

### token-log

- makes true:
  - no log record a `pages` call writes, at any level, holds the token's value; `uv run --with pytest pytest tests/test_sync_job.py` shows it
  - `fetch` still receives the token as its second argument; the same command shows it
  - `pages` keeps its signature, `def pages(config: SyncConfig, fetch: Fetch) -> Iterator[Rows]`
- owes: tests for each behavior in `tests/test_sync_job.py`, written and seen failing before the code that passes them
- known in advance: `pages` logs with `log.info("GET %s token=%s", url, config.token)`, the one call that receives the token, read 2031-05-06
- delegates: none
- yours to settle: the test cases, and everything inside the owned paths that no contract states

## Notes
