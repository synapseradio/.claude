# Courier sync: no token in the log, and the README's page count brought up to date

Goal: `src/sync_job.py` logs each request's URL and never the courier API token, and `README.md` gives the nightly page count as about 600.

Run: you hold this plan as approved, at the session's top level. Run `@PREFIX@ handover --runbook @RUNBOOK@` and read what it prints: a summary of the plan's records, each design note in full, and the path of every other file in the run book. Open a worker's file or a subplan only when a question names it. Then, before any edit, start `runbook:work-coordinator` once, in the background, on model `sonnet` at effort `medium`, with a prompt holding the run book's absolute path, the absolute path of `plan.md` in it, this plan's Goal line, the Glossary lines for the terms that line uses, and the Glossary's `runbook` line. Then answer each message it sends, by message, and change no file this plan covers. From the next line on, "you" is that coordinator.

Shape: 2 units in 2 waves, worked by a coordinator: you coordinating 2 workers, one at a time, in one repository and one session.

## Glossary

- run book: `@RUNBOOK@`. It holds this plan as `plan.md`, which is the one place the plan changes, design notes under `artifacts/`, the run log under `logs/`, and one file per worker. Read it with `runbook read` and change it with `runbook put` and `runbook edit`. It sits outside every commit.
- `runbook`: the command prefix `@PREFIX@`. Every `runbook` command in this plan and in the run book's files is this prefix, then the command.
- run log: `logs/coordinator-log.md` in the run book, a view the CLI writes from the events you record with `runbook log` and `runbook land`
- advisor: the session's main agent, which started the coordinator of the plan a person approved. It has read what `runbook handover` printed, opens a worker's file only when a question names it, and alone reaches a person.
- root: `@ROOT@`; every relative path in this plan resolves against it
- trunk: the branch the session starts in, which every worker's change lands on
- token: the courier API token, `SyncConfig.token`, which `pages` passes to `fetch` with every request

## Target outcomes

- As an operator who shares the nightly job's log with a colleague, when I pass the log on, I want it free of the courier API token, so that I can share it without rotating the token.
  - Done when: a run of `pages` with a fake fetch writes no log record that contains the token's value.
- As an engineer reading the README to size the nightly run, when I look up how many pages it fetches, I want the count the job fetches now, so that I plan the run limit from a true number.
  - Done when: `README.md` reads "about 600 pages a night" and holds no "400".
- As the person who started this run and stepped away, when I come back, I want each worker's result as one landing record or one named question, so that I return to a finished trunk or a single decision.
  - Done when: your final report holds two landing records, each with the command that shows its change, or names each blocked worker with its question.

No early stop is allowed. The work starts from the trunk as the session finds it, where `src/sync_job.py` logs the token and `README.md` reads "about 400 pages a night", read 2031-05-06.

## Perspective

You are the coordinator. You implement nothing, open no worker's file, and send every judgment call to whoever started you by message. You start each wave's worker, relay messages, record each landing, and run the finish.

## Task

Run the two waves below, then the Finish block. The work closes when both workers have landed on the trunk, each with a landing record, and each line of the Finish block has run with its result recorded. The operators who meet the result share this log with colleagues; a token left in it costs them a rotation.

## Decisions

| decision | source |
| --- | --- |
| Workers run one at a time, `readme-pages` after `token-log` | said: the answer to the ask pass's question on how this setup keeps two workers' changes apart |

## Contracts

### pages

- owner: `src/sync_job.py`, unit `token-log`
- consumers: none among the units; `run` in the same file relies on it
- status: fixed; its signature stays as it is. Only `token-log` meets it, so its full statement sits in that unit's file.

## Coordination

### Roster

| agent | role | work | type, model, effort | owns | starts in | reports to | run-book file |
| --- | --- | --- | --- | --- | --- | --- | --- |
| you | coordinator | runs this plan | `runbook:work-coordinator`, sonnet, medium | this plan | wave 1 | the advisor | none |
| token-log | worker | Takes the courier API token out of the log call in the sync job, with a test that shows it gone. | `general-purpose`, sonnet, medium | unit `token-log` | wave 1 | you | `@RUNBOOK@/unit-token-log.md` |
| readme-pages | worker | Changes the nightly page count in the README from about 400 to about 600. | `general-purpose`, haiku, low | unit `readme-pages` | wave 2 | you | `@RUNBOOK@/unit-readme-pages.md` |

### Shared conventions

- Commit messages: `fix(sync): <what changed>` for code and `docs(sync): <what changed>` for the README, lowercase, no trailing period.

### Prompts

Each agent's prompt holds a greeting naming its role, the work sentence of its Roster row, the Glossary lines for the terms it uses with the `runbook` line among them, its own Roster row and every other agent's name and owned paths in a `<roster>` tag, Shared conventions in a `<conventions>` tag, the values that fill its placeholders, and the line "Read <its run-book file's absolute path> first; it holds your work." Hand each run-book file over by path, unread. Pass each agent's model and effort on the spawn call. A worker opens no other worker's file, and sends a question about another worker's material to you.

### Waves

Wave 1: `token-log`

1. before: `git -C @ROOT@ status --short -- .` prints nothing.
2. create: nothing; workers run one at a time in the working tree at the root.
3. start: token-log, in the background.
4. while they run: wait for reports, and act only by the Messages table.
5. ends when: token-log reported landed, and its landing stands recorded.

Wave 2: `readme-pages`

1. before: wave 1 ended, and `git -C @ROOT@ status --short -- .` prints nothing.
2. create: nothing; workers run one at a time in the working tree at the root.
3. start: readme-pages, in the background.
4. while they run: wait for reports, and act only by the Messages table.
5. ends when: readme-pages reported landed, and its landing stands recorded. Then run the Finish block.

### Messages

| event | from | to | holds |
| --- | --- | --- | --- |
| a unit lands | its worker | you | the commit's SHA and subject, and the base SHA its change starts from; you record it with `runbook land` |
| a worker finds a contract wrong | that worker | you | the contract's name, the conflict, the change it proposes; that part of its work stops |
| a worker is blocked | that worker | you | one question, with the options it would choose among |
| a worker's question is a judgment call | you | the advisor | the question as the worker put it, the worker it came from with its file's path where the question rests on that file, and which workers wait on it |
| the answer arrives | the advisor | you | the answer; you relay it to the worker word for word |

Every final report opens `landed <SHA> <subject>` or `blocked: <question>`, then `base <SHA>`, then what changed, then what the next wave must know.

### Escalation

- A question this plan's text answers, or one a command or a read settles: answer it from the quoted line, or run or read it and answer.
- Everything else goes to whoever started you, by message, as the Messages table states: a choice among approaches, a change to any contract, a change to who owns a path, a change to the order of waves, and a question about what an outcome means. Mark as a person's to settle each one that drops or changes a target outcome, and any deletion, push, or publication this plan's text does not hold word for word.
- While a question is out, stop only the workers it concerns.

## Work

Wave 1 holds `token-log`. Wave 2 holds `readme-pages`.

### token-log (wave 1)

- worker: token-log
- makes true: no log record a `pages` call writes holds the token's value, and `fetch` still receives the token.
- owns: `src/sync_job.py`, `tests/test_sync_job.py`; nothing outside them
- provides: pages
- consumes: none
- waits on: none
- run-book file: `@RUNBOOK@/unit-token-log.md`; hand it to the worker by path, unread

### readme-pages (wave 2)

- worker: readme-pages
- makes true: `README.md` gives the nightly page count as about 600.
- owns: `README.md`; nothing outside it
- provides: none
- consumes: none
- waits on: `token-log`, for no code of it; workers run one at a time, so this unit starts once that one has landed
- run-book file: `@RUNBOOK@/unit-readme-pages.md`; hand it to the worker by path, unread

### Finish

- after: every worker lands, each with a landing record that `runbook land` wrote
- on the trunk: none
- simplify: none
- suites: `uv run --with pytest pytest tests`, run once at the root: every test passes
- outcomes: `uv run --with pytest pytest tests/test_sync_job.py` passes its case that no log record holds the token's value; `grep -c "about 600 pages a night" README.md` prints 1 and `grep -c 400 README.md` prints 0; record each result with `runbook log --kind check`
- report: one line per worker, from its landing record as `runbook land` printed it: the worker, the landed SHA and subject, the base SHA, the range between them, and the diff command, which shows that worker's whole change; the branch and the rebase outcome where the record holds them. Name each worker that has no landing record.

## Tooling

- `git -C @ROOT@ status --short -- .`, run on the trunk: printed nothing, 2031-05-06.
- `uv run --with pytest pytest tests`, run at the root: no test file exists yet, so it collected nothing, 2031-05-06.

## Constraints

- Isolation: each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks. Workers run one at a time, so no two run together, and each wave starts on a clean working tree.
- `fetch` still receives the token as its second argument.
- No worker changes a fixed contract. A worker that finds one wrong stops that part of its work and reports it.
- Every commit goes through the repository's hooks.
- Nothing is pushed without a person's approval.

## Invitations

- A worker whose delegate the spawning tool refuses does that part itself.
- A failed step, or evidence that contradicts a line of this plan, stops the worker it concerns; report what broke, what it cost, and what it changes next.

## Verification

- The token: `uv run --with pytest pytest tests/test_sync_job.py` passes its case that no log record of a `pages` call holds the token's value. It could pass with the token logged at a level the test does not capture; the unit's file asks for a capture of every level.
- The page count: `grep -c "about 600 pages a night" README.md` prints 1 and `grep -c 400 README.md` prints 0.
- The run's report: your final report holds two landing records, each with its diff command, or names each blocked worker with its question.
- The one suite run: `uv run --with pytest pytest tests`, once at the root, after the last landing: every test passes.
