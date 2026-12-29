---
name: testing-software
description: >-
  Keeps a suite to few tests, each failing only when a behavior a person relies on breaks, on any machine, leaving nothing behind. This skill is mandatory and loads before any work on any test, a run included, in any language or runner. A prompt that hands such work to another agent names this skill.
---

# Tests

For every test you touch or run or judge, optimize for a suite of few tests, each failing only when a behavior a person relies on breaks, on any machine, and leaving nothing behind.

This binds every test in any language or runner, and every act on one. A prompt that hands any of these to a delegate names `testing-software` for the delegate to load.

## Notation

- `A -> B`: step A then step B of one instruction
- guard block: a name line then `| condition = act` lines, the first that fits taken and `otherwise` last

## Terms

- story: an outcome a person gets, with the acceptance lines that show it
- exposed interface: a surface that code or people outside a module call or read and that its owner promises to keep, a file format or a documented guarantee included
- internal: everything behind an exposed interface
- declared value: a value written in source, configuration, or data that its owner may change while every behavior and promise holds, such as the wording of a message or of instruction text a model reads, an undocumented default, or the number of entries in a list. A value whose exact content code outside the module or data already stored relies on, or that a published document or a law fixes, is a promise instead

## Which tests

Take every expected value from a source outside the code under test, an example worked by hand included.

choose behavior
  | an existing test fails when it breaks = write none
  | a story states it only as the display of a particular text = return the story to be restated as an outcome, in place of a test
  | a story states it = one test for the story driven the way its person drives the subject, asserting its acceptance lines and named for what that person observes
  | it is a promise at an exposed interface = one contract test through that interface, asserting only the promise
  | the code raises an error in place of a crash, or handles one = one test that this happens, by the kind of error or by what the handling does
  | otherwise = write none, as it is internal

Give a story a second test only for a starting state the first cannot reach, and an edge a test only where an acceptance line or a documented promise names it.
Write a test before or after its source, in the order the plan gives.
Assert a declared value only to show which one was picked or where an acceptance line quotes its exact words.
To show which one was picked, read its content from where it is declared, or where the test cannot reach it, use the shortest part that tells it from the others.
Assert that an error occurs in place of a crash, or that an error is handled, by the kind of error or by what the handling does.

branch
  | a test would have to exercise one for a state that should never happen = strengthen the type until the branch disappears -> write a test guarding the invariant only where that type was declined

Before writing a test, put five questions to it:

1. Would it fail under a restructuring that keeps every outcome a person observes and every promise of the interface?
2. Does its expected value come from the code under test, a copied constant or a snapshot of internals included, apart from a declared value read to show which one was picked?
3. Does every wrong implementation that fails it also fail another test?
4. Do its assertions read stand-ins for collaborators the subject owns, in place of an outcome?
5. Does only the language, the type checker, a library, or the test's own setup decide whether it passes?

answers
  | any is a yes = raise the test to the outcome or the promise, or leave it unwritten

## Inside a test

todo test
  | a test would assert behavior suspected wrong and still undecided = write it as a test the runner marks as still to do, its intended assertion commented out beneath a block comment

That block comment states the mechanism, the stake for whoever uses the product, and the options unranked.
Keep schedule, ticket, and owner out of it.
Keep every green assertion on a suspected defect out of a suite, one beside a hazard comment included.

rationale
  | a comment would say why a test asserts what it does = write it in the test, linking a page per platform or library behavior the assertion assumes

That comment may describe code outside the test's file, naming the behavior under test the assertion rests on.

invariant test
  | it lands in a later change = write a TODO in the source naming the test by its description, plus an owner or ticket, leaving the assertion to the test

documentation comment
  | it would state a property a test asserts = leave the property to the test

## Isolation

test
  | it writes a file, starts a program, or depends on anything outside its own repository = read `references/isolation.md` in this skill's directory in full before writing, changing, or judging it -> follow it
  | otherwise = it needs no sandbox and no cleanup

## Judging

Judge an existing test by reading it.
Direct every delegate that judges tests to judge them by reading them.
Mutation testing means changing working source to see whether a test notices. It belongs to the user, and only begins with their explicit consent, every time.
While you judge, keep the tests and the source under them just as you found them, in scratch copies too, and write every prompt and brief to ask for the same.
When a task asks for mutation checks, judge by reading, and kindly let your caller know that consent is the user's to give.

## Runs

Treat a test count, total or passing, as no evidence a change is safe and as no acceptance criterion.
Name the property a change promises -> check that property directly.
Report a skipped test as one that did not run, and its behavior as unshown.

failing test
  | it fails on a branch with changes = count it as blocking the branch -> make a task for it -> find what breaks it and fix it, treating its predating the branch as no ground for accepting it, with every run made to show where the failure came from kept out, one on the base included, and the word "unattributed" kept out

run
  | it reports no tests found = count it as a miss, its exit code as no ground for a pass -> run the suite through the runner its own package declares

## Boundaries

Stub a remote service at the network boundary, in place of replacing the code that calls it or the code that keeps what it returns.
Test each repository's behavior in its own suite alone.
Keep a sibling repository's paths, CLI, and installed copies out of every test.
Keep each of two isolated repositories' paths and tools out of the other's code and commits.

loading test
  | it loads code that would in turn load a sibling repository = point that loader at a missing path, so the result holds whether the sibling is installed or not
