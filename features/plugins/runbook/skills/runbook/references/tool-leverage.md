# Tools that change the plan

This file holds what each found tool changes in the plan. Apply the section of each job a tool line names. A tool has a place in the plan only where it changes what the plan says: a command the executor runs, a step the plan can drop, or a constraint on how units are cut. With no tool line for a job, the plan uses that job's fallback.

`runbook tools --repo [a path in the repository] --runbook [the run book]` prints its findings as JSON under `jobs`, and writes a tool line for each finding of the jobs `commit_hooks`, `task_runner`, and `tracker`. For a tracker, a memory store, or a skill that appears only in your own tool and skill lists, write the tool line yourself with `runbook line add --runbook [the run book] --kind tool --job [the job] --text [the tool and where you saw it]`.

What keeps one worker's unfinished change out of another's checks has no section here: the installing setup provides it, and the isolation size line names it.

## Commit hooks

Found under `commit_hooks`: a hook manager's file, a `core.hooksPath` setting, or an executable hook.

Read the hook configuration and list what runs on a commit, and on which files.

- Hooks constrain how units are cut. Where a type checker or a test run fires on commit, every unit must leave the whole project passing with no other unit's work present. Cut units to fit, or put shared declarations in a unit that lands first.
- Each unit's checks line names the hook, with what it runs, in place of repeating commands the hook already runs. Keep in the checks line only what the hook leaves out.
- State in Constraints that every commit goes through the hooks, and that a hook's rejection becomes the next task.
- Hooks that write files, such as a formatter that fixes and restages, change what a worker sees after a commit. Say so beside the commit rule.

Fallback: the checks line carries every command, and each worker runs them before each commit.

## Task runner

Found under `task_runner`: a justfile, a Makefile, a Taskfile, package scripts, or a mise file. A finding whose `command` is null has the file and lacks the program: use the commands the file wraps.

- Name each check and build in Tooling as the runner's recipe, such as `just test`, since the recipe is what the repository maintains. Read the recipe once and state beside it what it runs.
- Where a recipe installs what a fresh copy of the repository needs before its checks run, name it as the first step each worker runs in its own copy.
- Where package scripts were found with a lockfile, run them through the package manager that lockfile belongs to.

Fallback: Tooling carries each raw command.

## Tracker

Found under `tracker` as commands on PATH, or as a tracker in your own tool list. A command on PATH says nothing about whether it is signed in; write a must verify line with a read that proves it before the plan depends on it.

- Where the request names a ticket or an issue, read it during gather, and cite it in the plan by its id as a binding document.
- Where the work ends in a pull request, state in the finish what opens it, with its base branch, and that its title and body wait for approval before anything is posted.
- Where units map to existing tickets, name the ticket beside the unit. Create or move tickets only where the user asked for that.

Fallback: the plan cites the request itself, and the finish ends at the trunk.

## Memory store

Seen only in your own tool list, as a tool that recalls or saves notes across sessions.

- During gather, recall what the store holds on the area the plan changes: earlier decisions, lessons, failures. Treat each as a lead and confirm it against the code before it becomes a known line.
- Give the finish a line that saves the decisions made and lessons learned as one note, with no logs.

Fallback: decisions live in the plan and the commit messages.

## Skills in the session

Seen only in your own skill list.

- A skill whose description says it simplifies changed code: give the plan's finish a line that runs it once, by its exact name, over what the units landed. With none in the list, leave that line out.
- A skill whose description names a framework or a tool a unit's owned paths use: name it beside that unit, by its exact name, for the worker to load before its first change.
