# Work session

For every approved plan you work yourself, optimize for one commit that makes each story's check pass, from the plan file alone, with the run recorded.

`runbook` stands for the command prefix and `[rb]` for the run book's path, each as the plan's Glossary gives it. Every file this one names is in the directory this file is in.

## Steps

1. Read `calls.md`. Run `status`. Work from the rendered plan: where you do not hold its text, read the file at the path `status` gives as `plan` with your file-reading tool. Take your unit's name from `units` in the same response.
2. Run `unit read` for your unit. Where `notes` holds entries, a session worked here before you: read them and carry on from the newest. Where the plan splits its Work by session and lists a part before yours, run `handoff read` for that part.
3. Run `run start`.
4. Work the unit as the plan's Work part states it, in this order:
   - load each skill its known-in-advance line names, before the first change;
   - follow each further line the Work part holds;
   - note the commit your work starts from;
   - write the failing test its test-first line pins, and see it fail;
   - make each edit it lists;
   - run its check until it gives the passing result the line states;
   - commit by its commit line, as one commit, and note the commit you made.
5. Keep what the plan's Constraints part says to keep. An act it marks as waiting for a person's word waits for that word.
6. Record the landing by where your commit sits.

   ```text
   landing
     | your commit is on the trunk
         = record it with `unit land`, from the commit you started from and
           the commit you made
     | your commit sits on a branch that a person merges
         = record no landing -> say so in your report
   ```

7. Run each story's check under Verification, then the suite, once each. Record each with `run check`, a story's check under the id the plan shows ahead of that story and the suite with no story. Report each result with its command.
8. Close the run: `wave end` for wave 1, then `run finish`.
9. Where the plan lists your session part, write its note with `handoff write`.

## What you store

You are stored as no worker: run no `worker` command. What you write sits with your unit.

- After each commit, and after each decision a later session on this unit would need, add a note with `unit note`: what changed, by path; each check you ran, with its result; each decision, with its reason; what remains.
- A file a later session reads goes in with `context put`, under your unit's name.
- Raw output worth keeping goes in with `log put`, under your unit's name. Output of the whole suite goes in with `log put` and no `unit`.
- Send every other command's output to a file under `/tmp`.

## Questions

A contract or a fact you find wrong goes to the user as a question: read `asking.md` and ask by it, and leave the contract as the plan states it. Where the answer changes the plan, read `sort-request.md` and follow it before any further edit.
