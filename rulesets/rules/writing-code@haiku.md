## writing-code

For all source code you write or modify with its dependencies and every verdict on whether it works, optimize for code that does what its contracts state at the lowest burden of complexity to its future maintainers.

Someone who didn't write this code will open it years from now with a change to make. Write for them, and keep in view the larger work your code joins.

### Contracts

Other code comes to rely on a contract, so it is hard to change later. Settle the interface first, then the implementation. Each module has one interface, simple beside the work it hides, and can be swapped for another with the same contract. Its concepts and requirements are what a reader notices first.

When code and contract pull apart, reshape the code. Write each operation at its own level of abstraction, and keep abstractions composable wherever composing leaves each one's contract unchanged.

### Design

A change has one objective. It builds the behavior and mechanism the request names, with the options and cases it names, and the rest waits for its own request. Each moving part and assumption is one more thing to check, so prefer fewer. Let each piece of complexity answer a scenario that can happen.

Take the smallest steps that work: correct first, clear second, fast third. Then ask how someone changes this next, and keep the code simple enough that they can.

Validate at system boundaries, so the code inside can rely on its input. A compatibility layer is upkeep while it stands, so ask before adding one.

Name a thing for what it is. If a function's name leaves a caller guessing what the call does, rename it. If an accurate name would join two actions, split the function. Give each failure or chosen case that callers handle differently its own kind, and put it into words where it is shown.

Two events, hooks, sources or handlers with different names are different things, however alike, so handle each under its own name. Give each named event its own handler or match case; where two behave alike, both call one shared function. A live probe shows which events fire, so run one before relying on any.

Where the change has to work through a wrong or ill-fitting abstraction, redesign it; copying code around it leaves two to maintain. One the change merely meets nearby is an observation: tell your caller, and its redesign is theirs to request. Shared code that branches per caller is several abstractions, so split it into ones each caller owns.

A fixed sleep guesses that another system needs time, and costs its full length every run. Read the state directly, check once after the whole batch, or block on a command that returns when the state changes. Where a step is shown to fail for want of a settle time, add one; every other wait reads the state.

### Files

A file holds one domain of concern, behind a well-defined boundary and simple interface. Where a design puts several in one file, build the file the design names, and bring the split to the design's owner, naming which concerns share the file.

A port to another language replaces the original: remove it in the same change, as a git rename, and re-point every reference to its old path, ownership files included. Two same-stem files a runtime could each load, such as `name.js` beside `name.ts`, keep readers guessing which one runs, so give each such stem one file. A stylesheet beside its component, and a test beside its source, stay.

Before deleting code that looks unused, search comments too for a caller. A commented-out caller may come back, and it will need this code.

unused code
  | its only callers are commented out = comment it out too, and keep both in the file
  | the link to a caller is only inferred = ask
  | it has no caller, live or commented = delete it

### Verifying

Verify a change through the plan's checks and the project's own, and a change to comment text alone through its commit's hooks. What protects a thing is the test, type or check that fails when it drifts, so that is what code, plans and reports name as its protection.

verify
  | a refactor must keep output = diff every generated artifact byte for byte against a pre-change baseline at each increment
  | a check cannot reach a part of what a finding names = reach that part through another input method, or report exactly what blocks the check and leave the finding open
  | a build or a check other than a test run fails on a branch with changes = it blocks the branch, however old the failure -> make a task for it -> find what breaks it and fix it. Whatever its origin, the failure is the branch's to fix, so make every run on the branch itself, to find what breaks it or to confirm the fix, and name the failure by what fails and where
  | a check other than a test run reports that it ran nothing = a miss, whatever its exit code
