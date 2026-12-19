# Gather: units

Read in the gather pass of every plan, at the step that cuts units, and by a delegate that cuts one unit into units.

For every cut of the work into units, optimize for units that each hold one topic, commit green alone, and meet their neighbours through contracts stated in full.

## Terms

- behavior: something a unit makes true that a person or a consuming unit can observe, stated with the command or observation that shows it
- waits on: a unit waits on another only where it needs code of that unit that does not exist yet and no fixed contract stands in for it, or where both rewrite the same function or region. Another unit's checks, a suite, CI, a review, or a deploy passing makes no wait
- wave: the units that run at the same time; the first wave waits on nothing, and each later wave waits only on earlier ones
- unit check: the exact tests a unit adds or changes, run through the runner's file or name filter, passing. Nothing broader runs before the unit's commit unless the user or the plan's own text orders it
- heavy plan: a plan with three or more units, or with units in more than one repository
- module map: a heavy plan's picture of its modules, how they relate, and the contract each relation carries, which the script draws from the unit and contract records

## Cut the units

Cut by topic, and count the units only after every topic has a unit record.

1. Name each topic the request and its story records hold, in the few words a person would use to ask for it alone. Where a name needs the word `and` to cover what it changes, split it into two names.
2. Add one unit record or more per topic with `record add`, so the unit records number at least the topics. Give each what the unit changes, the paths and regions it owns, the contracts it provides and consumes, and each unit it waits on with the code it needs from that unit. Hold a unit as waiting only on those units, whatever order the request lists the work in.
3. Trace each unit to the story it serves. Cut a unit that serves none, unless it shows a missing story. Treat a missing story as a request that changes what the work is, and read `sort-request.md`.
4. Name each unit's behaviors, and read inside a unit only as far as its boundaries and its behaviors need.
5. Look for foundation no unit yet holds: a step that sets up what later units need, or a contract, a fixture, or a convention that two or more units would each settle alone. Add each as a unit of its own, and name it in the waits of each unit that builds on it.
6. Order foundation first. Among the units free to start, the ones the most other units wait on go in the earliest wave that holds them.

Where a unit cannot commit green without another unit's work, take the first arm that fits.

```text
unit that cannot commit green alone
  | a contract can state everything it needs from the other unit
      = fix that contract, by Fix what a read can settle below, and keep
        both units
  | the other unit commits green without it
      = keep both units, and name the other unit in this unit's waits
  | neither commits green without the other
      = join the two into one unit, and name in its record each topic it
        holds
```

## Units that hold units

A unit may hold units. A unit serves the story whose Done when its change makes true, and a unit that serves two stories counts toward neither.

```text
cut a unit into inner units
  | the request's own words name it as a plan, a phase, or an initiative of
    its own
      = cut it
  | 4 or more units would serve one story record
      = add one unit that holds them
  | otherwise
      = leave it whole
```

- Give each inner unit the holding unit's name as its `parent`, and an `owns` inside what the holding unit owns. A wait, and a worker's `units`, may then name the holding unit for all of them.
- Where cutting the inner units needs reads you have not made, read `delegate-unit.md`.
- Only a unit that holds no unit is worked. Write `behaviors`, `owes`, `settle`, and every other work field on those units alone.

## Find each boundary

Walk every story through the change, from what the person does to where the result reaches them. Each place the story crosses from one unit to another, or from changed code into code the plan leaves alone, is a boundary. Place a boundary where two stories differ in person or in how often their needs change. Look also at these, which stories skip:

- a type, an enum, or a set of ids two units both name
- a file, a config key, an environment variable, or a message one unit writes and another reads
- a test helper, a fixture, or exact strings in assertions that two or more units' tests rely on
- an error or an empty result one unit returns and another must handle
- the order in which one unit calls another, where that order matters

Add a contract record for each boundary with `record add`, with one unit as with many. Read each boundary as it stands, and state what stays, what it becomes, and the data that crosses it. Where the change meets no boundary, add a known record that says what was read to know so; the write pass states it from there.

## Fix what a read can settle

Write each contract from the consuming side: what the caller wants to say, and what it must never have to know. Then state it in full, in the language of the code:

- the exact signature, with parameter and return types
- the data that crosses: what goes in, what comes out, and which side owns each value
- every case of each sum type and every id in each set, spelled as the code will spell them
- what happens on failure: the error type, the empty value, or the guarantee that none occurs
- the file each declaration lives in, and the one unit that owns that file

Set the contract record to fixed with `record set` once nothing in it waits on the work. Read existing code, types, docs, and test kits now to get there. Give each such read still open to a delegate by `delegate-question.md`, and start them all in one message.

Leave a contract open only where the work itself must show its shape, such as a spike's result or a measured limit. Fix the signature and leave open only the value the work will find. Each unit that consumes an open contract waits on the unit that provides it.

## Place each detail

Sort each detail by the first arm that fits.

```text
place detail
  | two or more units must agree on it: a signature, a type, the data that
    crosses a boundary, an id, a file format, a naming scheme
      = a contract record, or a shared convention the write pass states
        once, each stated in full
  | only a person chooses it: scope, a target outcome, a trade between
    outcomes
      = a decision record
  | a wrong choice is costly to undo, or no check the worker runs would
    catch it
      = a decision record, or a constraint the write pass states
  | planning found it and reading the unit's own paths would miss it: a
    test elsewhere that pins the old behavior, a caller with a special
    need, a trap in a library
      = that unit's known_in_advance
  | it sits inside one unit's owned paths, and a check catches a wrong
    choice
      = the unit's worker
```

The last arm holds every test case, the inputs and expected values of each test, the names of helpers and private types, the layout of files inside the owned paths, the order of work inside the unit, and how each behavior is built.
