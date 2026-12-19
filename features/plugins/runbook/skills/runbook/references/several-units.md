# Several units

This file holds how to cut the work into units, one per topic, which contracts to fix so units build at the same time, how much the plan states about each unit, and the module map. Cut the units, the first part of Gather, applies to every plan. Everything after it applies once the readiness lines hold two or more unit lines.

Which contracts the plan fixes decides what can run at the same time, more than which files collide. Two units that agree on a signature in advance are built apart, in any order, by agents that never speak. A unit that must discover the signature from another unit's code can only follow it.

## Terms

- topic: one subject the work changes, named in the few words a person would use to ask for it or to review it alone, such as "the bucket's refill rule" or "the install section of the README". Two changes share a topic only where one such name covers both without the word "and", and both serve the same story
- work unit: one topic's change that makes one commit, which passes its checks with no other unit's work present. Two topics are two units, even where one commit could hold both
- behavior: something a unit makes true that a person or a consuming unit can observe, stated with the command or observation that shows it
- waits on: a unit waits on another only where it needs code of that unit that does not exist yet and no fixed contract stands in for it, or where both rewrite the same function or region. Another unit's checks, a suite, CI, a review, or a deploy passing makes no wait
- wave: the units that run at the same time; the first wave waits on nothing, and each later wave waits only on earlier ones
- foundation: work that, done ahead, sets up what later work needs or takes effort out of it: work another unit waits on, or work that settles what two or more units build against, such as a contract, a fixture, or a convention. The same test decides what the skill's loop Sort a request calls pre-foundational
- unit check: the exact tests a unit adds or changes, run through the runner's file or name filter, passing. Nothing broader runs before the unit's commit unless the user or the plan's own text orders it
- hotspot: a file or function that two or more units rewrite
- heavy plan: a plan with three or more units, or with units in more than one repository
- module map: a heavy plan's picture of its modules, how they relate, and the contract each relation carries

## Gather

### Cut the units

Cut by topic, and count the units only after every topic has a unit line.

1. Name each topic the request and its stories hold, in the few words a person would use to ask for it alone. Where a name needs the word "and" to cover what it changes, split it into two names.
2. Write one unit line per topic with `runbook line add --runbook [the run book] --kind unit`. Name in it what the unit changes, what it owns, the contracts it provides and consumes, and each unit it waits on, with the code it needs from that unit. Hold a unit as waiting only on those units, whatever order the request lists the work in.
3. Trace each unit to the story it serves. A unit that serves none is cut, or shows a missing story; a missing story sends the loop to the align pass.
4. Name each unit's behaviors, and read inside a unit only as far as its boundaries and its behaviors need.
5. Look for foundation no unit yet holds: a contract, fixture, or convention that two or more units would each settle alone. Add it as a unit, so units built apart build against one answer.
6. Order foundation first. Among the units free to start, the ones the most other units wait on go in the earliest wave that holds them.

Where a unit cannot commit green without another unit's work, take the first arm that fits.

```text
unit that cannot commit green alone
  | a contract can state everything it needs from the other unit
      = fix that contract, by Turn waits into contracts below, and keep both units
  | the other unit commits green without it
      = keep both units, and name the other unit in this unit's waits
  | neither commits green without the other
      = join the two into one unit, and name in its line each topic it holds
```

Joining has a cost, which the last arm pays only because no other arm fits: the joined unit's worker holds both units' material, and neither part is built while the other is.

After the cut, `runbook status --runbook [the run book]` prints `worked_by`, computed from the count of unit lines and subplans. Read who works the plan from that field.

### Find each boundary

Walk every user story through the change, from what the person does to where the result reaches them. Each place the story crosses from one unit to another, or from changed code into code the plan leaves alone, is a boundary. A boundary belongs where two stories differ in person or in how often their needs change. Look also at these, which stories tend to skip:

- a type, an enum, or a set of ids two units both name
- a file, a config key, an environment variable, or a message one unit writes and another reads
- a test helper, a fixture, or exact strings in assertions that two or more units' tests rely on
- an error or an empty result one unit returns and another must handle
- the order in which one unit calls another, where that order matters

### Fix what a read can settle

Write each contract from the consuming side: what the caller wants to say, and what it must never have to know. Then state it in full, in the language of the code:

- the exact signature, with parameter and return types
- the data that crosses: what goes in, what comes out, and which side owns each value
- every case of each sum type and every id in each set, spelled as the code will spell them
- what happens on failure: the error type, the empty value, or the guarantee that none occurs
- the file each declaration lives in, and the one unit that owns that file

Mark the contract line fixed, with `runbook line set --runbook [the run book] [the contract's name] --status fixed`, once nothing in it waits on the work. Read existing code, types, docs, and test kits now to get there: what a read settles during planning costs one read, and left open it costs every consumer a wait. Where two or more such reads are open and your tool list holds a tool that starts a delegate, give each read to a delegate and start them all in one message.

A contract stays open only where the work itself must show its shape, such as a spike's result or a measured limit. Fix the signature and leave open only the value the work will find. Each unit consuming an open contract waits on the unit providing it.

### Turn waits into contracts

For each wait, sort what the waiting unit needs from the other by the first arm that fits.

```text
wait
  | its interface, to call or implement
      = fix the contract, name it in both unit lines as provides and consumes,
        and remove the wait
  | its real behavior, to pass an integration check
      = keep the wait, and move that check into a unit that runs after both
  | the same function or region to rewrite
      = sort the hotspot, below
```

A consumer of a fixed contract builds against the plan's statement and waits on no unit for it, so the unit that provides a type and the unit that names that type share a wave. Where a consumer's commit needs the declaration to exist, to compile or to pass type checks, choose by the first arm that fits.

```text
declaration
  | three or more units share declarations, or a type checker runs on commit
      = a contracts unit: a unit that commits every shared declaration and
        nothing else, as types and as stubs that fail loudly when called. It
        runs alone in the first wave, and every unit that needs a declaration
        names it in its waits
  | only tests need something to call
      = a local test double that follows the contract, written by the consumer
        and replaced by the integrating unit
  | otherwise = a contracts unit
```

### Widen the first wave

Run `runbook waves --runbook [the run book]` and act on the JSON it prints: fix each contract its `open_contracts` field names as holding units back, sort each hotspot its `hotspots` field lists by the guard below, and clear each entry of its `problems` field. Run it again after each change.

The step is done when the command exits 0, every contract left in `open_contracts` waits on a value the work itself must find, and every hotspot listed is split or left whole by the guard below. Where the command still exits 1 after two repairs, report its `problems` to whoever started you. Copy the `waves` field into the plan.

Where the isolation size line reads "one worker at a time", the unit the most units wait on runs first among the units free to start.

### Sort each hotspot

Units that share a hotspot run in sequence, however independent their logic is. Sort each hotspot by the first arm that fits.

```text
hotspot
  | each unit changes a different region of the file, and names that region
    in what it owns, as path#region
      = leave it whole; those units share a wave
  | each unit changes exactly one function of it, and two or more of the
    units change the same function
      = leave it whole, and say so in the plan: those units run in sequence,
        each waiting on the one before it, in the order they rewrite the
        function
  | otherwise = split it by ownership, in the three steps below
```

Two units left in sequence stay two units. Join them into one only by the last arm of the guard under Cut the units, where neither commits green without the other, since the joined unit's worker holds both units' material.

Split a hotspot by ownership:

1. Move each unit's logic into a file of its own, behind a fixed contract. These module units own different files and consume only contracts, so they all share one wave.
2. Give the hotspot to one integrator unit. It owns the file whole, wires the modules in through their contracts, and waits on every module unit, since its checks run the real code. It sits in a wave after theirs.
3. Give tests the same split: each module unit owns its module's test file, and the integrator owns the tests of the hotspot.

### Place each detail

Sort each detail by the first arm that fits.

```text
place detail
  | two or more units must agree on it: a signature, a type, the data that
    crosses a boundary, an id, a file format, a naming scheme
      = the plan, as a contract or a shared convention, stated in full
  | only a person chooses it: scope, a target outcome, a trade between outcomes
      = the plan, as a decision
  | a wrong choice is costly to undo, or no check the worker runs would catch it
      = the plan, as a decision or a constraint
  | planning found it and reading the unit's own paths would miss it: a test
    elsewhere that pins the old behavior, a caller with a special need, a trap
    in a library
      = that unit's "known in advance" line
  | it sits inside one unit's owned paths, and a check catches a wrong choice
      = the unit's worker
```

The last arm holds every test case, the inputs and expected values of each test, the names of helpers and private types, the layout of files inside the owned paths, the order of work inside the unit, and how each behavior is built.

## Write

### Contracts

- Give the plan a Contracts section ahead of Work, one entry per contract two or more units rely on: its name, its statement in full inside a code fence, the file and unit that own its declaration, each unit that consumes it, and whether it is fixed or open.
- Under each open contract, state what stays open, which unit closes it, and how that unit tells its consumers.
- State once, in Constraints, how a contract changes: a fixed contract changes only in the plan's Contracts section. Whoever builds a unit and finds a contract wrong or insufficient stops that part of the work and reports the conflict, with the change it proposes, before any unit on that contract continues.
- Name beside each unit the contracts it provides and consumes, by the names the Contracts section uses.
- Put the contracts unit, where there is one, alone in the first wave.

### Units

State each unit as what it makes true, and leave how to whoever builds it.

- behaviors: one line per thing a person or a consuming unit observes once the unit lands, each with the command that shows it. Take each from a story's "Done when" line or from a contract the unit provides. A behavior says what holds, "a bucket never refills above its capacity"; the inputs and numbers that prove it are a test case, and belong to the worker.
- contracts: the ones it provides and consumes, by name.
- owned paths: where it may write.
- checks: its unit check, and what it leaves unrun: the full suite, other units' tests, and every formatter, linter, or type check the commit hook already runs.
- known in advance: the facts the fourth arm of the place-detail guard puts here.

Name the kinds of output the unit owes outright: tests, docs, a migration. A worker builds what its lines name and treats the rest as unasked, so a unit that wants tests says "write the tests for each behavior, red first", and leaves the cases to the worker.

State an edge case only where a person decided it or a contract fixes it, as a behavior: "an unrecognised theme reads as dark".

List the units in wave order, state beside each what it waits on, and name each wave's units. Give a joined unit a line naming each topic it holds. Plan one full suite run for the whole plan, in the finish, after every unit lands.

### The module map

A heavy plan carries a module map ahead of its Contracts section, so a reader takes the shape of the work from it before reading any contract in full. Write it as arrow lines inside a fenced `text` block, in two parts:

```text
modules: [name] is a unit this plan changes, (name) is code it leaves alone
  [categories]  src/meter/categories.ts    wave 2
  [palette]     src/meter/palette.ts       wave 2
  [render]      src/meter/render.tsx       wave 3
  (config)      src/config.ts              unchanged

relations: provider --> consumer : contract, and the data that crosses
  [categories] --> [palette] : CategoryId, the six ids
  [categories] --> [render]  : categorize, MeterRow in, CategoryId out
  [palette]    --> [render]  : paletteFor, Theme in, Palette out
  (config)     --> [render]  : AppConfig, read only
```

- One line per module, with its paths and its wave.
- One line per relation, holding exactly one provider and one consumer, with the contract's name as the Contracts section spells it and the data that crosses in ten words or fewer. A provider with four consumers takes four lines.
- Draw every boundary the Contracts section holds, and only those.
- Keep the form to these lines, which read the same in a terminal, in the approval prompt, and in every Markdown viewer.

## Verify

Back to gather where one fails:

- Every unit line holds one topic, or names each topic it joins with the reason neither commits green without the other.
- Every boundary between two units carries a contract line.
- Every remaining wait names code no contract can stand in for, and none names a shared file alone.
- Each unit follows the units it waits on, and the plan's waves match the `waves` field `runbook waves --runbook [the run book]` prints, with the command exiting 0.
- The module units of each split hotspot share one wave, and its integrator sits in a later one.
- Every hotspot in the `hotspots` field that command prints is either split or left whole with its reason in the plan.

Back to write where one fails:

- Every fixed contract is stated in the plan as code a unit could paste, and every unit consumes only contracts the plan states in full.
- A heavy plan's module map holds one relation line per provider and consumer pair of each contract in the Contracts section, each naming one provider and one consumer the modules part lists.
- Every unit's lines hold behaviors, each naming the command that shows it, and hold no test case, test input, helper name, or step.
- Every unit that owes tests, docs, or a migration says so in words.
- Every detail two units must agree on stands in the Contracts section or in Shared conventions.
