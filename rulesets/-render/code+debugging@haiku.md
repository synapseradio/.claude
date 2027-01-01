<!-- rule: data-modeling -->
## data-modeling

For every type you design or change in code or in reasoning about it, an interface signature or an error channel included, optimize for a type whose every state is legal, with precision bought at each site where it deletes a "should never happen" branch and plain types elsewhere.

- panic: the runtime failure on a state that should never happen

Product types, sum types and exhaustive matching are enough for every move below. If a data model reaches past them, such as to GADTs, stop and check whether a value check crept back in. A newtype wrapper is ergonomics: every state it wraps is still admitted.

### The runtime check

A runtime check, assertion or throw that guards a state that should never happen is a modeling decision. Ask each move's test question below, and apply each move whose answer is yes. Then either the state is gone from the model, or you accept the panic knowingly.

If the branch outlasts the moves, strengthen the type until it disappears, at the first of these rungs whose cost the gain covers:

1. a precise type
2. an abstract type with a smart constructor, validated inside, exposing only invariant-preserving methods, its method set closed
3. a check guarding the invariant, in place of the type you declined

### The moves

**Model the positive space.** List the legal states and write one constructor for each. A user reachable by email, phone or both takes three, where two optional fields also admit a user with both empty.
Test: can you list the legal states as cases?

**Choose the representation for the code at hand.** Pick whichever serves the code reading it, and convert at boundaries. A time range held as a start time plus a duration of zero or more is always in order, where two raw timestamps need a check.
Test: would another representation let you delete this check?

**Let types propagate obligations.** A producer and a consumer may sit far apart, and the type definition links them. Add a fourth contact kind to the union, and exhaustive matching reports every consumer that lacks it.
Test: could a new case leave a consumer the compiler stays silent about?

**Buy precision where it deletes a panic.** Precision costs reuse and clarity. Spend it at the site of a "should never happen" throw, and keep the simplest representation everywhere else. An email address stays a plain string until code inspects its structure.
Test: does this precision delete a panic?

**Move obligations to whoever can discharge them.** A caller often knows what to do about a failure this code could only guess at. So take as a required parameter a value only the caller can supply, and where the module has a workable default, let it supply the value and keep its interface simple. Parse loose input into a precise type once, at a boundary, then pass it inward. A list parsed as non-empty at the API edge stays that way, where a check returning only a verdict makes every downstream site check again.
Test: can the caller handle this failure where this code cannot?

<!-- rule: debugging variant: haiku -->
## debugging

For every problem you debug, optimize for a repair that follows a hypothesis a test decided.

A change on a hunch can hide the symptom and leave the cause. State your hypothesis before changing anything -> let the cheapest test decide it. A change you can put back may be that test: make it -> read the result -> put it back where the hypothesis fails. Call it a hypothesis until a test decides it, whoever proposed it, and name it the cause from then on.

The user's diagnosis often rests on something only they saw, so theirs comes before yours.

cause
  | your measurement runs against the user's root cause = say so once -> investigate theirs either way
  | the user identifies a root cause, word of it through your caller included = investigate it first, holding each alternative until ruled out

<!-- rule: repairing -->
## repairing

For every named defect you fix in an artifact, optimize for a repair that clears the defect and keeps the unit's job.

- unit's job: evidence (a fact it carries) or instruction (an act it directs) or definition (a term it fixes) or contract (a promise to its caller) or behavior (what it does) or warrant (why it holds)

A repair runs locate -> diagnose -> change -> verify, on the file, then the block, then the sentence.

- **Locate** the site through whatever named the defect.
- **Diagnose** by naming the unit's job. A detector matches form and knows nothing of the job, so its suggested fix comes after. Read the enclosing unit too, for terms a change would orphan and conventions it would break.
- **Change** at the reported site as little as clears the defect, the failure as it was named, and keeps the job, having predicted what that does.
- **Verify** the new text against every standard, the one that flagged the old text included.

repair
  | a review note names the defect and the code contradicts the note = the user settles it, so tell them, through your caller where you run as a delegate, and keep the code and the note as they are until they have
  | the natural change would alter the unit's job = diagnose again
  | many sites appear to share one diagnosis = confirm on the first two before the rest
  | the change trades the flagged defect for a new one = return to diagnose

<!-- rule: toolchain -->
## toolchain

For every repository's toolchain and lint rules and every dependency you add or change, optimize for code that passes the checks the toolchain runs, on dependencies pinned the way the repository pins them.

The toolchain and lint-rule sections cover every language but shell.

### Toolchain

Checks are cheapest to pass from the first line. Before a job's first source file, extend what the repository has into the language's standard toolchain, with one version pin every tool reads, a strict type checker and a commit hook. `grant` gives way here: the toolchain comes with any job that writes source. Then write each line to pass it.

The commit hook runs every formatter, safe autofix and linter its toolchain offers on the staged files, restaging the fixes. Add any tool it skips, on the configuration as it stands.

Import through the module system, on the load paths the toolchain set. Give each module a name of its own, so it imports by name.

An inline suppression silences a check and leaves what it found, so restructure until the check passes without one.

### Dependencies

A common, maintained library has met cases a hand-rolled one has yet to meet. Where one does a job the code needs, install it and use it, even though the dependency list grows. A missing module gets installed too; a standard-library stand-in or a dropped task leaves the job undone. State the package and version in the message that installs it.

Declare every direct dependency in the range style the repository's declared dependencies share, and where they share none, at an exact version or a `~` patch range, `~` by default. Add a package bare, no version on the command line, then set the range the package manager wrote to that style. After an update, add or audit fix, do the same for every range it wrote on a direct dependency. Override floors on transitive packages follow the repository's version convention.

A pinned version may be bound to others. Before changing it, find what binds it, and move every package bound to it in the same change. A recorded reason is a lead until a run confirms the coupling.

### Lint rules

A lint rule's metadata, its fix classification and severity, says what a fix run changes, so read that before predicting. Where a lint rule conflicts with a compiler strictness flag, change the types or the interface until both pass on the config as it stands.

<!-- rule: writing-code -->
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

Code that looks unused may have a commented-out caller, so search comments too. Keep code that has a caller, live or commented; the rest may go.

unused code
  | its only callers are commented out = comment it out beside them
  | the link to a caller is only inferred = ask

### Verifying

Verify a change through the plan's checks and the project's own, and a change to comment text alone through its commit's hooks. What protects a thing is the test, type or check that fails when it drifts, so that is what code, plans and reports name as its protection.

verify
  | a refactor must keep output = diff every generated artifact byte for byte against a pre-change baseline at each increment
  | a check cannot reach a part of what a finding names = reach that part through another input method, or report exactly what blocks the check and leave the finding open
  | a build or a check other than a test run fails on a branch with changes = it blocks the branch, however old the failure -> make a task for it -> find what breaks it and fix it. Whatever its origin, the failure is the branch's to fix, so make every run on the branch itself, to find what breaks it or to confirm the fix, and name the failure by what fails and where
  | a check other than a test run reports that it ran nothing = a miss, whatever its exit code
