# Gather: tools

Read in the gather pass where a tool record has a job other than `asking`.

For every tool the gather pass found, optimize for a plan that changes only where the tool changes what the plan says.

Apply the section of each job a tool record names. Give a tool a place in the plan only where it changes a command the executor runs, a step the plan can drop, or a constraint on how units are cut. With no tool record for a job, use that job's fallback. Where the session's rules or the repository's docs name a tool for a job, use that tool for the job in place of a detected one.

The isolation size record names what keeps one worker's unfinished change out of another's checks, so no section here covers it.

## Commit hooks

Read the hook configuration, and list what runs on a commit and on which files.

- Cut units to fit the hooks. Where a type checker or a test run fires on commit, every unit leaves the whole project passing with no other unit's work present; where units cannot, put shared declarations in a unit that lands first.
- Name the hook once per worker with what it runs, and keep in each check command only what the hook leaves out.
- State in the plan's constraints that every commit goes through the hooks, and that a hook's rejection becomes the next task.
- Where a hook writes files, such as a formatter that fixes and restages, say so beside the commit rule.

Fallback: each check command carries every command, and each worker runs them before each commit.

## Task runner

- Name each check and build in the plan's tooling as the runner's recipe, such as `just test`. Read the recipe once, and state beside it what it runs.
- Where a recipe installs what a new copy of the repository needs before its checks run, name it as the first step each worker runs in its own copy.
- Where package scripts were found with a lockfile, run them through the package manager that lockfile belongs to.
- Where the tool record says the runner's file exists and its program is missing, name the commands the file wraps in place of its recipes.

Fallback: the plan's tooling carries each raw command.

## Tracker

A tracker command on PATH says nothing about whether it is signed in. Add a must-verify record with a read that proves it, with `record add`, before the plan depends on it.

- Where the request names a ticket or an issue, read it during this pass, and cite it in the plan by its id as a binding document.
- Where the work ends in a pull request, state in the plan's finish what opens it, with its base branch, and that its title and body wait for approval before anything is posted.
- Where units map to existing tickets, name the ticket beside the unit. Create or move tickets only where the user asked for that.

Fallback: the plan cites the request itself, and the finish ends at the trunk.

## Memory store

- Recall what the store holds on the area the plan changes: earlier decisions, lessons, failures. Treat each as a lead, and confirm it against the code before it becomes a known record.
- Give the plan's finish a line that saves the decisions made and the lessons learned as one note, with no logs.

Fallback: decisions live in the plan and the commit messages.

## Skills in the session

- A skill whose description says it simplifies changed code: have the plan's finish run it once, by its exact name, over what the units landed. With none in your skill list, the finish runs none.
- A skill whose description names a framework or a tool a unit's owned paths use: name it for that unit's worker, by its exact name, to load before its first change.
