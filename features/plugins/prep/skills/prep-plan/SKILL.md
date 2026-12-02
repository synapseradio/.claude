---
name: prep-plan
description: This skill should be used when the user asks to plan work, in plan mode or outside it, such as 'plan this', 'make a plan', 'how should we approach this', or 'what are the steps'; on every request to write a plan file; on every request to prepare work for another agent or a later session to carry out, such as a brief, a handoff plan, or a spec to build from; and on every entry into plan mode. It preps a scalable execution plan for a task. It first settles with the user what the work is and what they expect of it, as an intent line and user stories the user confirms. It then settles what no single worker can settle alone, every interface between units with the data it passes, what runs in parallel, and how agents coordinate, and leaves test cases and the detail inside each unit to the agent that builds it. It sizes the plan to the task, from a lean one-commit plan to coordinated waves across worktrees, repositories, and sessions, with each worker's material in a run-book file beside the plan. It ends through ExitPlanMode and hands the approved plan to a coordinating agent. It applies whenever work is about to be planned, scoped, broken into steps, briefed, or handed to another agent or session, even when the request never says 'plan'.
---

# Prep plan

For every plan file you write and every exit from plan mode, optimize for a plan that solves the problem its user confirmed and that an executor carries out holding only the plan file, with as much of the work as possible able to start at once.

This skill's directory is `${CLAUDE_SKILL_DIR}`; where that name shows unexpanded, use the base directory the skill was loaded from. Paths under `references/`, `assets/`, and `scripts/` resolve against it. Read a supporting file where a line below names it, and read it whole.

## Terms

- executor: the agent that runs the plan, a fresh instance holding the plan file and the files it names, and none of the conversation
- work unit: work that makes one commit, which passes its checks with no other unit's work present
- boundary: a place where the change meets code it leaves alone, or where two units meet
- contract: what both sides of a boundary rely on, such as a signature, a type, or a file format; fixed where the plan states it in full, open where only the work can show it
- plan-changing fork: a choice whose result could change the plan's next steps
- readiness file: the plan's items, one line each, in a working file among the session's scratch files, out of every commit
- reading: one meaning the request can hold for the problem the work solves or the result the user expects
- asking tool: AskUserQuestion, the tool that puts questions to the user as a dialog and returns their answers
- asking call: one AskUserQuestion call, holding from one to four questions
- show: print in your own message text, outside every tool call

## Standing through every pass

Until approval, change only the plan file, the readiness file, and the files a template below has you write.
Put the plan file where the harness or the request names; with neither, beside the readiness file.
Write each pass's results into the readiness file as they arrive, and gather only what an open line or step 3 of the align pass asks for.
In plan mode, write the readiness file, and ask the user to lift plan mode only where that write is refused. Where it stays refused, keep the readiness lines at the plan file's path, under a heading you remove before exit.

## Asking the user

Put every question to the user in an asking call, in every pass. Message text carries what you show and report, and ends with no question to the user, a numbered list of open questions included. Only the third arm of the align pass's answer guard, for a session that holds no AskUserQuestion, puts a question in message text.

- Write each question to stand alone, naming the items it asks about and the evidence it rests on, each by path. The dialog can cover the message text before it, so the question and its options are all the user is sure to see.
- Put an artifact a question reviews, the intent and story lines for one, in the `preview` field of each option that accepts it.
- Put every question open at the same moment into one asking call. With more than four open, send the four whose answers decide the most, then the rest in the next call.
- Where a skill in the session's skill list words questions, send its wording in an asking call.
- A plan's approval goes through ExitPlanMode alone, as the exit pass states.

## The passes

Planning runs as a loop of eight passes. After each, take the first Next arm that fits.

### 1. Align

Entered: the skill loads, or a later pass sends the loop here, which turns the intent line back to open.

Act, one step per message, in this order:

1. Read `assets/readiness-file.md`. Write the intent line, open, and the fewest story lines that cover the request, one per target outcome, from the request's own account of the work. A fix carries one story. Hold each answer the request supplies for step 5. A draft story's subject is a system, a module, or an agent, or the change serves more than one kind of person -> read `references/writing-user-stories.md`.
2. Look for AskUserQuestion in your own tool list, a deferred tool counted, write its tool line, and show whether the session holds it.
3. Look for readings in the problem: what is wrong, and where it occurs. Then run every read, check, and measurement whose result holds under every reading still open, such as the tool detection of the gather pass, each file and source the request names, the state of each check on the branch the work builds on, and what would tell each open reading from the others. Run them in parallel delegates where you can, and write each result as a tool line or a known line. Start in the background each one too long to finish before the asking call, and bring its result into the next call. Evidence goes into a question and never answers it, so a reading stays open until the user's answer closes it. The step is done when each of these has run once or runs in the background.
4. Show the intent and story lines, then ask what the work is, every open question in one asking call. With one reading, ask exactly one question: whether the lines say what the work is. With several, ask one question per open reading, with the readings as its options. Give each question the known lines that bear on it. Each question goes by the first arm that fits:

   ```text
   answer
     | the request states the answer, or states that the user confirms the lines
         = take it as the user's answer
     | a user is in the session, and your tool list holds AskUserQuestion
         = ask in an asking call
     | a user is in the session
         = show that the session holds no AskUserQuestion, then put the
           questions in a message that ends the turn
     | otherwise, another agent having started the run or the request saying
       that nobody answers
         = send the lines and the open questions to whoever started the run, by
           message where you hold a message tool and as your output otherwise
           -> stop, and write nothing further until an answer arrives
   ```

5. Write each answer into the lines, and show the changed lines again. Repeat steps 3 to 5 until the user confirms the lines as last shown, running in step 3 only what an answer opened. Then mark the intent line confirmed, and show who confirmed and in what words.

Ask here only what the work is. Every question of approach, of a tradeoff, of how the result behaves, or of a fact only the user holds waits as a must determine line for the ask pass.
While the intent line reads open, write no size, unit, or contract line and no plan file, and run nothing whose result holds under only one open reading.
Open each later message that presents the plan with the confirmed lines and who confirmed them.

Ends: the intent line reads confirmed. Next: size.

### 2. Size

Entered: align ends, or gather changes a unit line or a contract line.

Act: answer each question by the first arm that fits, and write a size line naming the fact that decided it. Read each file an arm names, one time.

```text
1 units     | the change makes one commit that passes its checks alone = one unit
            | otherwise = several units -> references/several-units.md
2 agents    | a wave holds two or more sizeable units that share no state, and
              you hold a tool that starts agents
                = a coordinator and one worker per unit -> references/workers.md
            | otherwise = one agent works every unit, in wave order
3 isolation | workers change one repository at the same time
                = lanes -> references/lanes.md
            | otherwise = the one branch and working tree the plan names
4 repos     | every changed file sits in one repository = one repository
            | otherwise = a block each -> references/several-repositories.md
5 sessions  | the work fits one context and waits on nothing outside the session
                = one session
            | otherwise = a handoff -> references/several-sessions.md
```

A unit is sizeable where its work outweighs a fresh worker's prompt and first reads.

Ends: each question has a size line, and each file an arm named has been read. Next: gather.

### 3. Gather

Entered: size ends, or a later pass sends the loop here.

Act:

- Find the tools, once per repository the plan changes. Run `uv run --python 3.15 --no-project "${CLAUDE_SKILL_DIR}/scripts/detect-tools.py" --repo [a path in the repository]`, installing `uv` first with `curl -LsSf https://astral.sh/uv/install.sh | sh` where it is missing, and write a tool line per finding. Read your own tool, skill, and agent lists for a tracker, a memory store, a simplify skill, and a coordinator agent, one whose description claims running an approved plan. A tool line names a found tool other than the asking tool -> read `references/tool-leverage.md`.
- Run the reads and checks that settle each must verify line and each assumed line, in parallel delegates where you can.
- Cut the work into units, and write a unit line for each.
- Write a contract line for each boundary the change meets, with one unit as with many. Read each boundary as it stands, and state what stays, what it becomes, and the data that crosses it.
- With several units, run `uv run --python 3.15 --no-project "${CLAUDE_SKILL_DIR}/scripts/plan-waves.py" [the readiness file]` until it exits 0.
- Run each check the plan will name once, on the branch the work builds on, and record its result.
- Run the Gather lines of each file a size arm named.

Ends: no assumed line remains, each must verify line has had its check run, each boundary and each unit has its line, and, with several units, `plan-waves.py` exits 0. Next: a unit line or a contract line changed since the last size pass -> size. Otherwise -> settle.

### 4. Settle

Entered: gather ends, or a later pass sends an unknown here.

Act: sort each unknown and each plan-changing fork met so far by the first arm that fits.

```text
settle
  | every result of it stays inside one unit's owned paths
      = leave it to that unit's worker
  | only the work observes it
      = a plan arm: the fork written into the plan, with the act under each
        result, and a must determine line for each act only the user chooses
  | a source or a check not yet run settles it
      = a must verify line
  | otherwise, a choice between approaches included
      = a must determine line, with each approach's tradeoff
```

Ends: each unknown met so far is sorted. Next: a must verify line stands -> gather. A must determine line stands -> ask. Otherwise -> write.

### 5. Ask

Entered: settle ends with a must determine line open.

Act: put the must determine lines to the user in grouped rounds, one asking call per round, each with its evidence by path, each question by the answer guard of the align pass. A question the request directs you to settle yourself becomes a decision line, inferred, with your reason. Write each answer in as a decision line, confirmed, and clear its must determine line.

Ends: no must determine line remains. Next: an answer changes the intent line or a story line -> align. An answer opens an unknown or contradicts a known line -> settle. Otherwise -> write.

### 6. Write

Entered: settle or ask ends with no must verify and no must determine line open.

Act: read `references/plan-lines.md`, then fill the template the size lines select, replacing each bracket with what it describes and leaving an empty part out with its heading. Follow the Write lines of each file a size arm named.

```text
form, the first arm that fits
  | one unit and one agent = assets/plan-lean.md
  | otherwise = assets/plan-brief.md
parts, each arm whose size answer holds
  | a coordinator and workers = a file per worker, assets/run-book-file.md
  | lanes = an entry per lane and one finish block, assets/lane-block.md
  | several repositories = a block each, assets/repo-block.md
  | a handoff = a note per session boundary, assets/handoff-note.md
example, where a bracket's own words leave its content unclear
  | the lean form = references/example-lean-plan.md
  | the brief form = references/example-coordinated-plan.md
```

Ends: each bracket of each selected template is filled or left out with its heading. Next: writing met an unknown or a plan-changing fork -> settle. Otherwise -> verify.

### 7. Verify

Entered: write ends.

Act: reread each cited source at the head of the branch the work builds on, dating each read -> check open branches and pull requests for changes to the same paths -> read the plan as its executor would, holding nothing else, against the list below -> run the Verify lines of each file a size arm named.

- Each target outcome matches its confirmed story line, and its subject is a person.
- Each contract the change meets is stated in full.
- Each line is one the executor acts on, two or more agents rely on, or the approval rests on.

Ends: every check above has run. Next: a source changed, an open branch or pull request changes the same paths, or a Verify line marked gather fails -> gather, with each stale known line turned back into a must verify line. Any other check fails -> write. Otherwise -> exit.

### 8. Exit

Entered: verify ends with every check passing.

Act: call ExitPlanMode, entering plan mode first where it is off. Ask for a plan's approval only through ExitPlanMode.

Ends: ExitPlanMode returns. Next: a rejection whose feedback changes the intent line or a story line -> align. Any other rejection -> settle, with the feedback as the unknowns it raises. Approval -> read `references/hand-over.md`, and hand the plan over by it.
