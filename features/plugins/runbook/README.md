# runbook

runbook plans work before it starts and then runs the approved plan. It holds a planning skill, a coordinator agent, and one command-line script that both use.

## What it does

- **Settles what the work is first.** The skill writes an intent line and one user story per topic of your request, and asks you to confirm them before it sizes anything.
- **Cuts one unit per topic.** Each topic of the request becomes a work unit that makes one commit and passes its checks alone. Two topics are two units, even where one commit could hold both.
- **Writes every plan in a run book.** A run book is a directory that holds the plan as `plan.md`, the planning records as `state.json`, and one file per worker. The setting `runbook_home` decides where run books are created.
- **Checks each plan against its template.** `runbook lint` names every missing part, and the plan reaches you for approval only once the lint passes. The text you approve is a byte-for-byte copy of `plan.md`.
- **Keeps your session light.** A plan with one unit is worked by the session that holds the approval. A plan with two or more units, or with a subplan, goes to the coordinator agent, which the session starts before it makes any edit. The coordinator runs one worker per unit in waves, and sends every judgment call back to the session.
- **Records each landing.** For every worker the run book keeps the base commit, the landed commit, the range between them, and the command that shows that worker's whole change, so you can review each change after the run.

## What it needs

- `uv` on your PATH. Every command runs as `uv run --python 3.15 --no-project [plugin root]/skills/runbook/scripts/runbook.py`, and `uv` fetches Python 3.15 where it is missing. The script uses the standard library alone.
- `git`, in each repository a plan changes.
- For a plan with two or more units: a tool in your session that starts agents.

## The one allow rule

The planner and the coordinator reach every run-book file and every file of the plugin through the script, never through a file tool. One Bash allow rule in your settings therefore covers a planning run and a coordinator run:

```text
Bash(uv run --python 3.15 --no-project [plugin root]/skills/runbook/scripts/runbook.py *)
```

Write `[plugin root]` as the absolute path the plugin is installed at. No read or edit rule on the run-book home is needed.

What the rule leaves outside it:

- A worker's own commands. Each worker sends its command output to a file in its own working directory or under `/tmp`, and the run book takes none of it. A worker's edits, tests, and commits need whatever your settings ask of any agent that changes code.
- Whatever your setup uses to isolate workers, described below.

What is unverified about the rule, stated plainly:

- Whether it approves a call that ends in a quoted heredoc, which `runbook put` and `runbook edit` use, has not been tested. Where such a call still prompts, the skill writes the content to a file under `/tmp` and passes `--from [that file]` instead.
- Whether a rule written without quotes approves a call that quotes the script's path has not been tested. Where a call still prompts, write the rule to match the command as the prompt shows it.
- Where the plugin is installed from a cache, the plugin root holds a version segment and changes with each update, so the rule needs rewriting after an update.
- Whether the one rule stops every prompt has not been observed end to end. To check it: in a fresh session whose settings hold this rule alone, plan a change with two topics and count the prompts.

## The isolation your setup provides

A plan whose workers run at the same time states this guarantee, and your setup must meet it:

> each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks

The plan keeps the first half itself: it decides which paths and regions each worker owns, and `runbook lint` refuses a wave in which two workers own the same path or region.

Your setup keeps the second half. It needs a way to give each worker a copy of the repository's files that no other worker's unfinished change reaches, such as a separate checkout per worker or a container per worker, with four acts the plan can write as commands: create the copy, commit in it, land its change on the trunk, and remove it. Say how in the repository's own instructions, where the planner looks for it. The plugin names no mechanism of its own and ships none.

Where the planner finds no mechanism, it asks you which one your setup has, and offers the alternative: workers run one at a time, each starting when the one before it has landed. That alternative meets the guarantee with no mechanism at all.

## Setting

`runbook_home` is a path template for where each plan's run book is created. Its tokens are `{data}`, `{home}`, `{project}`, `{branch}`, `{repo}`, and `{plan}`; the plugin's manifest describes each. The default, `{data}/runbooks/{project}/{plan}.runbook`, keeps run books in the plugin's data directory by project. Run books sit outside every commit unless your template puts them inside a repository.

## Where to read more

- `skills/runbook/SKILL.md`: the planning loop, pass by pass, and every `runbook` command it uses.
- `agents/work-coordinator.md`: how an approved plan with workers is run.
- `skills/runbook/references/example-lean-plan.md` and `example-coordinated-plan.md`: one whole plan of each form.
- `docs/direction.md`: what plans nested inside plans leave open.
