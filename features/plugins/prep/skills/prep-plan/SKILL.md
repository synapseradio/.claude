---
name: prep-plan
description: This skill should be used when the user asks to plan work, in plan mode or outside it, such as 'plan this', 'make a plan', 'how should we approach this', or 'what are the steps'; on every request to write a plan file; on every request to prepare work for another agent or a later session to carry out, such as a brief, a handoff plan, or a spec to build from; on every entry into plan mode; and whenever another agent asks for a plan of one part of a larger plan. It preps a scalable execution plan for a task. It first settles with the user what the work is and what they expect of it, as an intent line and user stories the user confirms. It then settles what no single worker can settle alone, every interface between units with the data it passes, what runs in parallel, and how agents coordinate, and leaves test cases and the detail inside each unit to the agent that builds it. It sizes the plan to the task, from a lean one-commit plan to coordinated waves across worktrees, repositories, sessions, and subplans. It writes every plan inside a run book, a directory at the home the plugin's setting names, with each worker's material in a file of its own there. It sorts a request that arrives mid-planning and returns to the pass it left, and it hands reads and side work to delegates. It ends by publishing the plan unchanged to the plan-mode file and calling ExitPlanMode, and the run book's contents then decide whether the session works the plan itself or starts a coordinating agent. It applies whenever work is about to be planned, scoped, broken into steps, briefed, or handed to another agent or session, even when the request never says 'plan'.
---

# Prep plan

For every plan you write and every exit from plan mode, optimize for a plan that solves the problem its user confirmed, that lives in its run book from its first line and reaches approval as an exact copy, and that an executor carries out holding only the plan and the files it names, with as much of the work as possible able to start at once.

This skill's directory is `${CLAUDE_SKILL_DIR}`; where that name shows unexpanded, use the base directory the skill was loaded from. Paths under `references/`, `assets/`, and `scripts/` resolve against it. Read a supporting file where a line below names it, and read it whole.

## Terms

- executor: the agent that runs the plan, a fresh instance holding the plan and the files it names, and none of the conversation
- run book: the directory that holds one plan, as `plan.md`, with `artifacts/` for working files, `logs/` for logs, and one file per worker
- plan: the file `plan.md` in the run book, the one place the plan is written and changed
- plan-mode file: the file the harness names in its plan mode message once plan mode is on. ExitPlanMode shows that file to the user and takes no plan text of its own
- work unit: work that makes one commit, which passes its checks with no other unit's work present
- boundary: a place where the change meets code it leaves alone, or where two units meet
- contract: what both sides of a boundary rely on, such as a signature, a type, or a file format; fixed where the plan states it in full, open where only the work can show it
- foundation: work that, done ahead, sets up what later work needs or takes effort out of it: another unit waits on it, or two or more units would each settle it alone
- plan-changing fork: a choice whose result could change the plan's next steps
- readiness file: the plan's items, one line each, in the file `artifacts/readiness.md` of the run book
- pass: one of the eight stages of the planning loop below
- reading: one meaning the request can hold for the problem the work solves or the result the user expects
- delegate: an agent you start, which reports to you
- whoever started you: the user, where you are the session's main agent; otherwise the agent whose prompt you run under
- subplan: a plan for one part of a larger plan, written by a planner that another planner started, in a run book nested inside that planner's run book
- asking tool: AskUserQuestion, the tool that puts questions to the user as a dialog and returns their answers
- asking call: one AskUserQuestion call, holding from one to four questions
- show: print in your own message text, outside every tool call

## Standing through every pass

Until approval, write only inside the run book. The plan-mode file receives the plan by the loop Publish the plan and by nothing else. Work the user asks for mid-planning is the one exception, and the loop Sort a request carries it out.
Write each pass's results into the readiness file as they arrive, and gather only what an open line or step 4 of the align pass asks for.
Keep the readiness file's pass line current: rewrite it at each change of pass, and whenever what the pass waits on changes.
Where a message arrives mid-pass that asks for anything other than an answer to what the pass put to its sender, run Sort a request before the pass's next step.
Where plan mode is on and a write into the run book is refused, ask the user to lift plan mode, carry on with every step that writes nothing, and hold each write until it is lifted.
Two acts belong to the session's main agent alone: entering plan mode, and asking a person. Where another agent started you, your questions go to whoever started you, and your plan goes back to them by the first arm of the exit pass.

## The run book

Every plan has a run book, a one-agent plan included. This command creates it. Run again, it adds what is missing and leaves each existing file as it is.

```bash
uv run --python 3.15 --no-project "${CLAUDE_SKILL_DIR}/scripts/runbook.py" init --home "${user_config.runbook_home}" --data "${CLAUDE_PLUGIN_DATA}" --plan-name [plan name]
```

Where `uv` is missing, install it first with `curl -LsSf https://astral.sh/uv/install.sh | sh`. Every command of the script exits 2 on a usage error and 3 on a path it cannot read or write, with one line on stderr that names the argument and the fix; act on that line.

### Open the run book

Entered: step 1 of the align pass calls it; the write pass calls it again with a form and file names.

1. Choose the plan name once: a few words that name the work, lowercase, joined by hyphens, matching `[a-z0-9][a-z0-9-]*`. Use the same name in every later run.
2. Run the command by the first arm that fits, from a directory inside the repository the work changes, or with `--cwd [a path inside it]`.

   ```text
   open
     | your prompt names the run book of whoever started you
         = init --parent [that run book's absolute path] --plan-name [plan name],
           in place of --home and --data
     | otherwise
         = the command as written above
   ```

3. From the write pass, add `--form lean` or `--form brief`, which writes `plan.md` from that form's template, and one `--file [name].md` per run-book file, which writes each with its header.
4. Read the JSON object the command prints. On the first run, create the readiness file at `artifacts/readiness.md` under its `runbook` path, and write that path and its `plan` path there as a known line.

Recurses: never.
Ends: the command exits 0, and the readiness file holds the run book's absolute path.
Next: the step that called it.

### Publish the plan

Entered: the third arm of the exit pass calls it.

1. Enter plan mode where it is off. Take the plan-mode file's path from the harness's plan mode message.
2. Run `uv run --python 3.15 --no-project "${CLAUDE_SKILL_DIR}/scripts/runbook.py" publish --runbook [the run book] --to [the plan-mode file]`, which copies `plan.md` there byte for byte.
3. Run the same command with `check` in place of `publish`. Exit 0 says the two files hold the same bytes.
4. Call ExitPlanMode.

```text
publish
  | the publish command is refused
      = Read plan.md, then Write to the plan-mode file every character
        that Read returned, in the same order, with nothing added, cut, or
        reworded -> step 3
  | check exits 1
      = step 2 again
```

The plan-mode file holds a copy and is changed by these steps alone. Every change to the plan goes into `plan.md`, and this loop then runs again.

Recurses: never.
Ends: `check` exited 0, and ExitPlanMode returned.
Next: the exit pass's Next line.

## Asking the user

Put every question to the user in an asking call, in every pass. Message text carries what you show and report, and ends with no question to the user, a numbered list of open questions included. Only the third arm of the align pass's answer guard, for a session that holds no AskUserQuestion, puts a question in message text.

- Write each question to stand alone, naming the items it asks about and the evidence it rests on, each by path. The dialog can cover the message text before it, so the question and its options are all the user is sure to see.
- Put an artifact a question reviews, the intent and story lines for one, in the `preview` field of each option that accepts it.
- Put every question open at the same moment into one asking call. With more than four open, send the four whose answers decide the most, then the rest in the next call.
- Where a skill in the session's skill list words questions, send its wording in an asking call.
- A plan's approval goes through ExitPlanMode alone, as the exit pass states.

## Loops the passes call

Each loop below has a name. A pass, a reference file, or another skill runs one by naming it.

### Sort a request

Entered: during any pass, the user or whoever started you asks for something other than an answer to what the pass put to them: a fix on the side, work to do before the rest, or a change to the work itself.

1. Confirm that the readiness file's pass line names the pass in progress and what it waits on.
2. Sort the request by the first arm that fits.

   ```text
   sort request
     | it changes what the work is: the intent line or a story line would
       read differently with it
         = write it into those lines -> go to the align pass, the intent line open
     | it is foundation for this plan: a later unit would build on its result,
       or wait on it
         = pre-foundational -> run Delegate a mission on it now -> write its
           result as a known line
     | it touches no path the planned work changes
         = a side lane -> run Delegate a mission on it now, on a branch of its
           own -> keep one side line for it in the readiness file
     | otherwise
         = ask its sender which of the three it is, by the align pass's answer guard
   ```

3. Show which arm the request took, and the pass planning resumes at.

Recurses: where a further request arrives while a mission is out, run this loop on it.
Ends: the request stands in the readiness file, as changed intent or story lines, a known line or a line awaiting the mission's report, or a side line.
Next: after the first arm, the align pass. After any other arm, the pass the pass line names, at the step it had reached.

### Delegate a question

Entered: a pass needs a read, a check, a measurement, or research, and you hold a tool that starts agents. Skip it, and do the read yourself, where the whole of it fits one tool call.

1. State the question, what counts as an answer, the sources to start from, and the form of the return: findings, each with its path and line, its URL, or the command that showed it; or an explanation with its sources.
2. Start a delegate on the question, on haiku wherever every step it takes can be written into its prompt, and otherwise at the pair the blocks of `references/workers.md` give. Start the delegates of every question open at the same moment in one message. Run in the background each one the pass can go on without.
3. On each return, write each cited finding as a known line with its citation, and each finding that arrives without one as a must verify line.

Recurses: where a question spans more parts than one delegate's context holds, such as several repositories or subsystems, its delegate runs this loop on each part and returns the findings joined, as far down as the spawning tool's depth limit allows.
Ends: each question has its known lines or a must verify line.
Next: the step that called it.

### Delegate a mission

Entered: Sort a request hands it pre-foundational work or a side lane. Where you hold no tool that starts agents, do the work yourself by step 1's lines, then go to step 4.

1. Write the mission: what it makes true, the paths it may change, the check that shows it done, where it lands, and its report's first line, `landed [SHA] [subject]` or `blocked: [question]`. Pre-foundational work lands on the branch the plan builds on. A side lane lands by its own branch.
2. Start one delegate on it, in the background, at the pair the blocks of `references/workers.md` give, with its steps written out and haiku chosen wherever every step can be written now.
3. Carry on at the pass the pass line names, with every step that rests on nothing the mission changes. Name the mission in the pass line as what the remaining steps wait on.
4. On its report, write a known line for pre-foundational work, with its SHA and what now exists, and turn each known line read from the paths it changed back into a must verify line. For a side lane, bring its side line up to date.

Recurses: where a mission is too large to state as one delegate's work, its delegate plans it as a subplan, by the loop Delegate a subplan in `references/subplans.md`.
Ends: the mission's report stands in the readiness file.
Next: the pass the pass line names.

## The passes

Planning runs as a loop of eight passes. After each, take the first Next arm that fits.

### 1. Align

Entered: the skill loads, or a later pass or Sort a request sends the loop here, which turns the intent line back to open.

Act, one step per message, in this order:

1. Run Open the run book.
2. Read `assets/readiness-file.md`. Write the pass line, then the intent line, open, and the fewest story lines that cover the request, one per target outcome, from the request's own account of the work. A fix carries one story. Hold each answer the request supplies for step 6. A draft story's subject is a system, a module, or an agent, or the change serves more than one kind of person -> read `references/writing-user-stories.md`.
3. Look for AskUserQuestion in your own tool list, a deferred tool counted, write its tool line, and show whether the session holds it.
4. Look for readings in the problem: what is wrong, and where it occurs. Then run every read, check, and measurement whose result holds under every reading still open, such as the tool detection of the gather pass, each file and source the request names, the state of each check on the branch the work builds on, and what would tell each open reading from the others. Run each by Delegate a question, and write each result as a tool line or a known line. Bring the result of each one still running into the next asking call. Evidence goes into a question and never answers it, so a reading stays open until the user's answer closes it. The step is done when each of these has run once or runs in the background.
5. Show the intent and story lines, then ask what the work is, every open question in one asking call. With one reading, ask exactly one question: whether the lines say what the work is. With several, ask one question per open reading, with the readings as its options. Give each question the known lines that bear on it. Each question goes by the first arm that fits:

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

6. Write each answer into the lines, and show the changed lines again. Repeat steps 4 to 6 until the user confirms the lines as last shown, running in step 4 only what an answer opened. Then mark the intent line confirmed, and show who confirmed and in what words.

Ask here only what the work is. Every question of approach, of a tradeoff, of how the result behaves, or of a fact only the user holds waits as a must determine line for the ask pass.
While the intent line reads open, write no size, unit, or contract line and no plan text, and run nothing whose result holds under only one open reading.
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
6 subplans  | a part of the work, an aspect, a wave, a phase, or an initiative,
              needs a gather pass of its own before its units can be cut, and
              its edge can be stated now as a goal and contracts
                = a subplan for each such part -> references/subplans.md
            | otherwise = one plan
```

A unit is sizeable where its work outweighs a fresh worker's prompt and first reads.
The second answer also decides who works the approved plan: one agent leaves the run book holding the plan alone, which the session that holds the approval works itself; workers put a file each into the run book, which a coordinator then runs.

Ends: each question has a size line, and each file an arm named has been read. Next: gather.

### 3. Gather

Entered: size ends, or a later pass sends the loop here.

Act:

- Find the tools, once per repository the plan changes. Run `uv run --python 3.15 --no-project "${CLAUDE_SKILL_DIR}/scripts/detect-tools.py" --repo [a path in the repository]`, and write a tool line per finding. Read your own tool, skill, and agent lists for a tracker, a memory store, a simplify skill, and a coordinator agent, one whose description claims running an approved plan. A tool line names a found tool other than the asking tool -> read `references/tool-leverage.md`.
- Run the reads and checks that settle each must verify line and each assumed line, each by Delegate a question.
- Cut the work into units, and write a unit line for each.
- Look for foundation: each step that, done ahead, sets up what later steps need or takes the most effort out of them. Give each a unit line of its own, and order it ahead of what builds on it.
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

Act: read `references/plan-lines.md`. Run Open the run book with the form the size lines select and a `--file` for each run-book file. Then fill `plan.md` and each run-book file where the command wrote them, replacing each bracket with what it describes and leaving an empty part out with its heading. Follow the Write lines of each file a size arm named.

```text
form, the first arm that fits
  | one unit and one agent = lean, assets/plan-lean.md
  | otherwise = brief, assets/plan-brief.md
parts, each arm whose size answer holds
  | a coordinator and workers = a file per worker, assets/run-book-file.md
  | lanes = an entry per lane and one finish block, assets/lane-block.md
  | several repositories = a block each, assets/repo-block.md
  | a handoff = a note per session boundary, assets/handoff-note.md
  | subplans = an entry per subplan, as references/subplans.md states it
example, where a bracket's own words leave its content unclear
  | the lean form = references/example-lean-plan.md
  | the brief form = references/example-coordinated-plan.md
```

Ends: each bracket of `plan.md` and of each run-book file is filled or left out with its heading. Next: writing met an unknown or a plan-changing fork -> settle. Otherwise -> verify.

### 7. Verify

Entered: write ends.

Act: reread each cited source at the head of the branch the work builds on, dating each read -> check open branches and pull requests for changes to the same paths -> read the plan as its executor would, holding nothing else, against the list below -> run the Verify lines of each file a size arm named.

- Each target outcome matches its confirmed story line, and its subject is a person.
- Each contract the change meets is stated in full.
- Each line is one the executor acts on, two or more agents rely on, or the approval rests on.
- The plan states its run book's absolute path, and its Run line says who works the plan as `runbook.py status --runbook [the run book]` reports it in `worked_by`: `session` for a run book holding the plan alone, `coordinator` for one holding a worker file.

Ends: every check above has run. Next: a source changed, an open branch or pull request changes the same paths, or a Verify line marked gather fails -> gather, with each stale known line turned back into a must verify line. Any other check fails -> write. Otherwise -> exit.

### 8. Exit

Entered: verify ends with every check passing.

Act: take the first arm that fits.

```text
exit
  | another agent started you
      = send whoever started you the run book's absolute path, the plan's Goal
        line, each contract at the plan's edge by name, and each question still
        open, by message where you hold a message tool and as your output
        otherwise -> stop, with plan mode and ExitPlanMode left to the
        session's main agent
  | a subplan is still out, or a delegate you started still runs
      = wait for each to return -> write what it returned into the readiness
        file -> take this guard again
  | otherwise
      = run Publish the plan
```

Ask for a plan's approval only through ExitPlanMode.

Ends: whoever started you holds the run book's path, or ExitPlanMode returns. Next: a rejection whose feedback changes the intent line or a story line -> align. Any other rejection -> settle, with the feedback as the unknowns it raises. Approval -> read `references/hand-over.md`, and hand the plan over by it.
