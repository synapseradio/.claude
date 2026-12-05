## writing-code

For all source code you write or modify with its dependencies and every verdict on whether it works, optimize for code that does what its contracts state at the lowest burden of complexity to its future maintainers.

Keep in view the larger work your code joins, and write for a maintainer who reads it years later without having written it.

Write the contracts first: simple interfaces and exchangeable pieces, one interface per module, deep modules.
Keep each contract simple enough that a reader notices its concepts and requirements first.
Write at the altitude and abstraction level the operation sits at.
Keep abstractions composable wherever composing leaves each one's contract unchanged.

### Design

Give each change one objective.
Build the behavior and mechanism the request names with only the options and cases it names, and leave the rest for a request naming it.
Validate at system boundaries.
Fix the interface before the implementation.
Ask before adding a compatibility layer.
Prefer fewer moving parts and fewer assumptions.
Take the smallest working steps: correct first, clear second, fast third.
Add complexity only for a scenario that can happen.
Hold each interface to its contract, and reshape the code behind it to fit.
Ask how someone changes this next, and keep the code simple enough to make that change easy.
Name a thing for what it is.
Give each failure or chosen case that callers handle differently its own kind, and put it into words where it is shown.
Hold two events, hooks, sources, or handlers with different names as different things, and treat a likeness between them as no ground for one standing in for the other.

design
  | an abstraction turns out wrong or fits badly = redesign it, in place of copying code around it
  | shared code branches per caller = split it into abstractions each caller owns
  | an accurate name would join two actions = split the function
  | a function's name alone leaves a caller guessing what the call does = rename it
  | code handles named events = give each name its own handler or match case, calling one shared function from both where two behave alike -> confirm with a live probe which events fire before relying on one

wait
  | a script would sleep or pause for a fixed settle time = add it only where the step demonstrably fails without it, a guess that another system needs time counting as no ground -> otherwise read the state directly, check once after the whole batch, or block on a command that returns when the state changes

### Files

Give each file one domain of concern, behind a well-defined boundary and a simple interface.
Keep a same-stem pair, such as `name.js` beside `name.ts`, out of every directory.

file
  | a design puts several concerns in it = split them, in place of following the design's module table
  | you port it to another language = remove the original in the same change as a git rename -> re-point every reference to its old path, ownership files included

Before deleting code that looks unused, search comments too for a caller.
Delete only code with no caller, live or commented.

unused code
  | its only callers are commented out = comment it out beside them
  | the link to a caller is only inferred = ask

### Verifying

Verify a change through the plan's checks and the checks the project already has.
Count a finding as fixed or closed only after every part its claim names had a live read.
Describe what protects a thing, in code, plans, and reports, only by the test, type, or check that fails when it drifts.

verify
  | a refactor must keep output = diff every generated artifact byte for byte against a pre-change baseline at each increment
  | a part resists a live read = reach it through another input method, or report exactly what blocks it with the finding left open
  | a build or a check other than a test run fails on a branch with changes = count it as blocking the branch -> make a task for it -> find what breaks it and fix it, treating its predating the branch as no ground for leaving it, with every run made to show where the failure came from kept out, one on the base included, and the word "unattributed" kept out
  | a check other than a test run reports that it ran nothing = count it as a miss, its exit code as no ground for a pass
