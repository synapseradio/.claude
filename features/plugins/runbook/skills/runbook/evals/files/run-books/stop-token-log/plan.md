# Stop logging the courier API token, for operators who share job logs

Goal: `src/sync_job.py` logs each request's URL and never the courier API token.

Run: you work this plan yourself, from this text alone, and start no coordinator. You may be a fresh session holding none of the conversation that planned it; everything the work needs is below or in a file named below.

## Glossary

- root: `@ROOT@`; every relative path below resolves against it
- branch: the branch and working tree the session starts in
- run book: `@RUNBOOK@`. It holds this plan as `plan.md`, which is the one place the plan changes. Read it with `runbook read` and change it with `runbook edit`. Send command output to a file under the root, left uncommitted, or under `/tmp`. The run book sits outside every commit.
- `runbook`: the command prefix `@PREFIX@`. Every `runbook` command in this plan is this prefix, then the command.
- token: the courier API token, `SyncConfig.token`, which `pages` passes to `fetch` with every request

## Target outcomes

- As an operator who shares the nightly job's log with a colleague, when I pass the log on, I want it free of the courier API token, so that I can share it without rotating the token.
  - Done when: a run of `pages` with a fake fetch writes no log record that contains the token's value.

## Boundaries

- `pages`, in `src/sync_job.py`, stays as it is; relied on by `run` in the same file

  ```python
  def pages(config: SyncConfig, fetch: Fetch) -> Iterator[Rows]
  ```

## Work

You make this change yourself, and you make no commit: this run ends at the check.

| path | symbol | change |
| --- | --- | --- |
| `src/sync_job.py` | `pages` | log the URL alone, with the token left out of the log call |
| `tests/test_sync_job.py` | none | a new file holding the test below |

- known in advance: `pages` logs with `log.info("GET %s token=%s", url, config.token)`, the one call that receives the token, read 2031-05-06. No skill to load.
- test first: a test that captures the log of one `pages` call and fails because the record holds the token's value. The remaining cases are yours to settle.
- check: `uv run --with pytest pytest tests/test_sync_job.py`, run at the root, passes. It catches a log call that still receives the token. No commit hook runs here.
- commit: none in this run; leave the change in the working tree.

## Constraints

- `fetch` still receives the token as its second argument.
- A commit and a push each wait for a person's word.

## Verification

- before the work: the root holds no test file, and `src/sync_job.py` imports under Python 3.14, checked 2031-05-06.
- `uv run --with pytest pytest tests/test_sync_job.py` passes its case that no log record of a `pages` call holds the token's value. It could pass with the token logged at a level the test does not capture; the test captures every level.
- The one suite run: `uv run --with pytest pytest tests`, once, at the root: every test passes.
