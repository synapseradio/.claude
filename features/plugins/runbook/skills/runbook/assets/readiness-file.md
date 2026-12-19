# Readiness file

`artifacts/readiness.md` in the run book is a view: the CLI writes it from the records in `state.json` after every command that changes one, and overwrites any hand edit. Read it with `runbook read --runbook DIR --file artifacts/readiness.md`. Change what it shows only by changing a record, with the command the table below gives for that record's kind.

## Readiness view

The view holds one line per record, in this form. Each angle-bracketed string stands for a value the CLI prints. A record's id is its kind, a hyphen, and a number, or its name for a unit and a contract.

```markdown
- pass: <the pass in progress> | waits: <what it waits on>
- intent <id>: text: <text> | status: <open or confirmed> | by: <who confirmed it, and the words>
- story <id>: text: <text> | done_when: <an end state someone can observe>
- size <id>: question: <isolation, repos, sessions, or subplans> | answer: <answer> | fact: <the fact that decided it>
- tool <id>: job: <job> | text: <the tool and its evidence, or "nothing found"> | source: <detected or found>
- decision <id>: text: <text> | source: <said, shown, or inferred> | status: <open or confirmed>
- known <id>: text: <text> | source: <source> | read_on: <date>
- assumed <id>: text: <text> | evidence: <the evidence to seek>
- must-verify <id>: text: <text> | check: <the check that settles it> | status: <open or checked> | result: <the known record it became>
- must-determine <id>: text: <text> | status: <open or answered> | decision: <the decision record it became>
- contract <name>: status: <fixed or open> | boundary: <the boundary it sits on>
- unit <name>: changes: <what it changes> | owns: <paths, each with #region where another unit changes the same path> | provides: <contracts> | consumes: <contracts> | waits: <units, each with the code it needs>
- side <id>: text: <text> | status: <running or landed> | sha: <SHA> | subject: <subject>
- file: name: <a worker file's name> | kind: <unit, lane, or researcher> | reader: <the one agent or lane it is written for> | units: <unit names>
- subplan: name: <name> | runbook: <its absolute path> | status: <out or returned> | goal: <its Goal line> | owner: <the agent that runs it> | contracts: <names>
```

## The command for each record

Write `runbook line add --runbook DIR --kind KIND` with the fields its row names. A bracketed field is optional, and `P...` takes one or more values. `runbook line add --help` and `runbook line set --help` print every flag.

| line in the view | `--kind` | fields of `runbook line add` | what changes it afterwards |
| --- | --- | --- | --- |
| intent | `intent` | `--text` | `runbook line set ID --status confirmed --by WORDS`, with who confirmed it and the words |
| story | `story` | `--text --done-when` | `runbook line set ID` with the field to change |
| size | `size` | `--question --answer --fact`, one record per question: `isolation`, `repos`, `sessions`, `subplans` | `runbook line set ID` with the field to change |
| tool | `tool` | `--job --text` | `runbook tools --repo PATH --runbook DIR` adds one record per tool it detects |
| decision | `decision` | `--text --source [--status]` | `runbook line set ID --status confirmed` |
| known | `known` | `--text --source --read-on` | `runbook line drop ID`, once evidence contradicts it |
| assumed | `assumed` | `--text --evidence` | `runbook line set ID` with its check, which turns it into a must-verify record |
| must-verify | `must-verify` | `--text --check` | `runbook line set ID --status checked --known-text TEXT --source SOURCE`, which adds the known record it became |
| must-determine | `must-determine` | `--text` | `runbook line set ID --status answered` with the answer, which adds the decision record it became |
| contract | `contract` | `--name --status --boundary` | `runbook line set NAME --status fixed` |
| unit | `unit` | `--name --changes --owns P... [--provides C...] [--consumes C...] [--waits 'UNIT: needs'...]` | `runbook line set NAME` with the field to change |
| side | `side` | `--text` | `runbook line set ID --status landed` with its SHA and subject |

Three lines of the view come from other commands, and `runbook line add` takes none of them:

| line in the view | written by |
| --- | --- |
| pass | `runbook pass --runbook DIR --to PASS`, with `--waits` for what the pass waits on. Planning that was interrupted resumes at the pass this line names. |
| file | `runbook file new`, one record per worker file |
| subplan | `runbook init --parent RUNBOOK --plan-name SLUG` adds it as `out`, and `runbook return` in the subplan's run book marks it `returned` |

## What a record holds

A story's subject is a person who is inconvenienced, blocked, or dissatisfied with how things stand.

A tool the session's rules or the repository's docs name for a job outranks a detected one for that job.

A claim a source settles becomes a known record, with its source and the date read, and stays settled until evidence contradicts it. An assumed record becomes a must-verify record once its check is named. A change that meets no boundary gets one known record saying so, with what was read to know it.

The isolation size record names the mechanism of the installing setup that keeps workers apart, or reads "one worker at a time" where no wave holds two workers.
