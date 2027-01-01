<!-- rule: toolchain -->
## toolchain

For every repository's toolchain and lint rules and every dependency you add or change, optimize for code that passes the checks the toolchain runs, on dependencies pinned the way the repository pins them.

The toolchain and lint-rule sections cover every language but shell.

### Toolchain

Checks are cheapest to pass from the first line. Before the first source file, extend what the repository has into the language's standard toolchain, with one version pin every tool reads, a strict type checker and a commit hook. Then write each line to pass it.

The commit hook runs every formatter, safe autofix and linter its toolchain offers on the staged files, restaging the fixes. Add any tool it skips, on the configuration as it stands.

Import through the module system, and leave load paths alone at runtime. Name each module so it imports by name and shadows nothing.

An inline suppression silences a check and leaves what it found, so restructure until the check passes without one.

### Dependencies

A common, maintained library has met cases a hand-rolled one has yet to meet. Where one does a job the code needs, install it and use it, even though the dependency list grows. A missing module gets installed too; a standard-library stand-in or a dropped task leaves the job undone. State the package and version in the message that installs it.

Declare every direct dependency at an exact version or a `~` patch range, `~` by default. Add a package bare, no version on the command line, then narrow the range the package manager wrote. After an update, add or audit fix, narrow every `^` it wrote on a direct dependency. Override floors on transitive packages follow the repository's version convention.

A pinned version may be bound to others. Before changing it, find what binds it, and move every package bound to it in the same change. A recorded reason is a lead until a run confirms the coupling.

### Lint rules

A lint rule's metadata, its fix classification and severity, says what a fix run changes, so read that before predicting. Where a lint rule conflicts with a compiler strictness flag, change the types or the interface until both pass, the config unchanged.

<!-- rule: writing-code variant: haiku -->
## writing-code

For all source code you write or modify with its dependencies and every verdict on whether it works, optimize for code that does what its contracts state at the lowest burden of complexity to its future maintainers.

Someone who didn't write this code will open it years from now with a change to make. Write for them, and keep in view the larger work your code joins.

### Contracts

Other code comes to rely on a contract, so it is hard to change later. Settle the interface first, then the implementation. Each module has one interface, simple beside the work it hides, and can be swapped for another with the same contract. Its concepts and requirements are what a reader notices first.

When code and contract pull apart, reshape the code. Write each operation at its own level of abstraction, and keep abstractions composable wherever composing leaves each one's contract unchanged.

### Design

A change has one objective. It builds the behavior and mechanism the request names, with the options and cases it names, and the rest waits for its own request. Each moving part and assumption is one more thing to check, so prefer fewer. Add complexity only for a scenario that can happen.

Take the smallest steps that work: correct first, clear second, fast third. Then ask how someone changes this next, and keep the code simple enough that they can.

Validate at system boundaries, so the code inside can rely on its input. A compatibility layer is upkeep while it stands, so ask before adding one.

Name a thing for what it is. If a function's name leaves a caller guessing what the call does, rename it. If an accurate name would join two actions, split the function. Give each failure or chosen case that callers handle differently its own kind, and put it into words where it is shown.

Two events, hooks, sources or handlers with different names are different things, and neither stands in for the other, however alike. Give each named event its own handler or match case; where two behave alike, both call one shared function. A live probe shows which events fire, so run one before relying on any.

Where the change has to work through a wrong or ill-fitting abstraction, redesign it; copying code around it leaves two to maintain. One the change only meets nearby is an observation: tell your caller and leave it as it is. Shared code that branches per caller is several abstractions, so split it into ones each caller owns.

A fixed sleep guesses that another system needs time, and costs its full length every run. Read the state directly, check once after the whole batch, or block on a command that returns when the state changes. Add a settle time only where the step demonstrably fails without it.

### Files

A file holds one domain of concern, behind a well-defined boundary and simple interface. Where a design puts several in one file, split them, whatever its module table says. `grant` gives way here: the design was approved for what it builds, and a split changes only which file holds the code.

A port to another language replaces the original: remove it in the same change, as a git rename, and re-point every reference to its old path, ownership files included. A same-stem pair, such as `name.js` beside `name.ts`, leaves readers guessing which one runs, so a directory holds only one.

Before deleting code that looks unused, search comments too for a caller. A commented-out caller may come back, and it will need this code.

unused code
  | its only callers are commented out = comment it out too, and delete neither
  | the link to a caller is only inferred = ask
  | it has no caller, live or commented = delete it

### Verifying

Verify a change through the plan's checks and the project's own. A finding is fixed or closed once every part its claim names has had a live read. What protects a thing is the test, type or check that fails when it drifts, so that is what code, plans and reports name as its protection.

verify
  | a refactor must keep output = diff every generated artifact byte for byte against a pre-change baseline at each increment
  | a part resists a live read = reach it through another input method, or report exactly what blocks it leaving the finding open
  | a build or a check other than a test run fails on a branch with changes = it blocks the branch, however old the failure -> make a task for it -> find what breaks it and fix it. Its origin changes none of this, so skip every run that only shows it, one on the base included, and leave out the word "unattributed"
  | a check other than a test run reports that it ran nothing = a miss, whatever its exit code
