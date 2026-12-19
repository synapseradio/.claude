# runbook

runbook plans work before it starts and then runs the approved plan. It holds a planning skill, a coordinator agent, and one command-line script that both use.

## What it does

- **Settles what the work is first.** The skill records an intent and one user story per topic of your request, and asks you to confirm them before it sizes anything.
- **Cuts one unit per topic.** Each topic of the request becomes a work unit that makes one commit and passes its checks alone. Two topics are two units, even where one commit could hold both.
- **Keeps every plan in a run book.** A run book is a directory whose `state.json` stores the plan as JSON: its fields, its records, its workers, and each unit's notes and landing. The script renders `plan.md`, `plan-documents/readiness.md`, and one `units/[unit]/unit.md` per unit from that JSON after every write; a unit that holds units sits under the unit that holds it. The setting `runbook_home` decides where run books are created.
- **Checks each plan before you see it.** `runbook validate` names every missing field and every conflict as a code, and `runbook publish` copies the plan to you for approval only once it passes. The text you approve is a byte-for-byte copy of `plan.md`.
- **Keeps your session light.** A plan with one unit is worked by the session that holds the approval. A plan with two or more units goes to the coordinator agent, which the session starts before it makes any edit. The coordinator runs one worker per unit in waves, and sends every judgment call back to the session.
- **Records each landing.** For every unit the run book keeps the base commit, the landed commit, the range between them, and the command that shows that unit's whole change, so you can review each change after the run.

## The commands

Every call is `runbook COMMAND --runbook [run book]`, with its data as one JSON object on standard input or in the file `--from` names, and every response is one JSON object on the first line of standard output. The planning commands are `open`, `status`, `pass move`, `wait set`, `wait clear`, `validate`, `publish`, `approve`, and `reopen`; the record commands are `record add`, `record set`, `record drop`, `record list`, `tools`, and `waves`; the file commands are `plan set`, `plan read`, `worker set`, `worker drop`, `worker read`, `unit read`, `unit note`, and the `put` and `read` pairs for documents, context files, answers, logs, and handoff notes; the run commands are `run start`, `run check`, `wave end`, `run finish`, `run stop`, `worker spawn`, `worker report`, and `unit land`. `docs/design/command-line.md` gives each command's fields, responses, and reasons.

## What it needs

- `uv` on your PATH. Every command runs as `uv run --python 3.15 --no-project [plugin root]/skills/runbook/scripts/runbook.py`, and `uv` fetches Python 3.15 where it is missing. The script uses the standard library alone.
- `git`, in each repository a plan changes.
- For a plan with two or more units: a tool in your session that starts agents.

## The one allow rule

The planner and the coordinator change the run book through the script alone, and read the skill's references with their file tool. One Bash allow rule in your settings therefore covers every run-book write of a planning run and a coordinator run:

```text
Bash(uv run --python 3.15 --no-project [plugin root]/skills/runbook/scripts/runbook.py *)
```

Write `[plugin root]` as the absolute path the plugin is installed at. No edit rule on the run-book home is needed.

What the rule leaves outside it:

- A worker's own commands. Each worker keeps the output it needs with `runbook log put`, which the rule covers. A worker's edits, tests, and commits need whatever your settings ask of any agent that changes code.
- Whatever your setup uses to isolate workers, described below.

What is unverified about the rule, stated plainly:

- Whether it approves a call that ends in a quoted heredoc, which every data-carrying call uses, has not been tested. Where such a call still prompts, the caller writes the JSON to a file under `/tmp` and passes `--from [that file]` instead.
- Whether a rule written without quotes approves a call that quotes the script's path has not been tested. Where a call still prompts, write the rule to match the command as the prompt shows it.
- Where the plugin is installed from a cache, the plugin root holds a version segment and changes with each update, so the rule needs rewriting after an update.
- Whether the one rule stops every prompt has not been observed end to end. To check it: in a fresh session whose settings hold this rule alone, plan a change with two topics and count the prompts.

## The isolation your setup provides

A plan whose workers run at the same time states this guarantee, and your setup must meet it:

> each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks

The plan keeps the first half itself: it decides which paths and regions each worker owns, and `runbook validate` refuses a wave in which two workers own the same path or region.

Your setup keeps the second half. It needs a way to give each worker a copy of the repository's files that no other worker's unfinished change reaches, such as a separate checkout per worker or a container per worker, with four acts the plan can write as commands: create the copy, commit in it, land its change on the trunk, and remove it. Say how in the repository's own instructions, where the planner looks for it. The plugin names no mechanism of its own and ships none.

Where the planner finds no mechanism, it asks you which one your setup has, and offers the alternative: workers run one at a time, each starting when the one before it has landed. That alternative meets the guarantee with no mechanism at all.

## Setting

`runbook_home` is a path template for where each plan's run book is created. Its tokens are `{data}`, `{home}`, `{project}`, `{branch}`, `{repo}`, and `{plan}`; the plugin's manifest describes each. The default, `{data}/runbooks/{project}/{plan}.runbook`, keeps run books in the plugin's data directory by project. Run books sit outside every commit unless your template puts them inside a repository.

## Where to read more

- `skills/runbook/SKILL.md`: the entry file, with the planning loop and the reference each pass reads from `skills/runbook/references/`.
- `agents/work-coordinator.md`: how an approved plan with workers is run.
- `docs/design/`: the command-line design, the reference design, and the record of each decision behind them.
- `docs/direction.md`: what units nested inside units leave open.
