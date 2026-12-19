---
name: runbook
description: This skill should be used when the user asks to plan work, in plan mode or outside it, such as 'plan this', 'make a plan', 'how should we approach this', or 'what are the steps'; on every request to write a plan file; on every request to prepare work for another agent or a later session to carry out, such as a brief, a handoff plan, or a spec to build from; on every entry into plan mode; and whenever another agent asks for a plan of one part of a larger plan. It preps a scalable execution plan for a task. It applies whenever work is about to be planned, scoped, broken into steps, briefed, or handed to another agent or session, even when the request never says 'plan'.
---

# Runbook

For every plan you write and every exit from plan mode, optimize for a plan that solves the problem its user confirmed, that lives in its run book from its first line and reaches approval as an exact copy, and that an executor carries out holding only the plan and the files it names, with as much of the work as possible able to start at once.

## The `runbook` command

One script does every read and write of the run book and of this skill's own files. Its prefix is this command line.

```bash
uv run --python 3.15 --no-project "${CLAUDE_SKILL_DIR}/scripts/runbook.py"
```

Below, `runbook` stands for that prefix, so `runbook status --runbook [rb]` is the prefix followed by `status --runbook [rb]`, and `[rb]` is the run book's absolute path. Write the prefix out in full in every call. Where `${CLAUDE_SKILL_DIR}` shows unexpanded, put the base directory the skill was loaded from in its place. Where `uv` is missing, install it first with `curl -LsSf https://astral.sh/uv/install.sh | sh`. A delegate that runs a `runbook` command gets the prefix in its prompt, with the directory written as an absolute path.

Reach each file by the first arm that fits.

```text
file
  | a reference or an asset of this skill
      = runbook show [its name, without .md]; runbook show --list prints the names
  | a file in the run book, plan.md and each worker file included
      = runbook read --runbook [rb] --file [its path inside the run book],
        with --section [a heading] for one section
  | a run-book file you create or replace whole
      = runbook put --runbook [rb] --file [its path], the content on stdin;
        a file under artifacts/ also takes --design for a design note
        or --output for a command's output
  | a change to a run-book file that exists
      = runbook edit --runbook [rb] --file [its path], edit blocks on stdin
  | otherwise, a source file in a repository or the plan-mode file
      = your file tools
```

The files `state.json`, `artifacts/readiness.md`, and `logs/coordinator-log.md` belong to the script, which rewrites them from its records. Change what they show through the `line` and `pass` commands alone.

An edit block holds the text to find and the text that takes its place. Several blocks in one call apply in order, all or none, and each block's old text must match exactly once.

```bash
runbook edit --runbook [rb] --file plan.md <<'EOF'
- Tooling: `make test` passed on `main` at `4be1c02`.
EOF
```

Where the harness refuses a `put` or `edit` call that carries a heredoc, write the content to a file under `/tmp` with your file-writing tool and pass `--from [that file]` in place of stdin.

Every command prints one JSON object on its first line. `show`, `read`, and `next` print a blank line and then text below it. Act on the exit code by the first arm that fits.

```text
exit code
  | 0 = done, or the answer is yes
  | the same command has exited non-zero after two repairs
      = stop the pass -> report the command and its last output to whoever
        started you
  | 1 = the answer is no, and the JSON names each reason
      = repair what it names -> run the command again
  | 2, 3, or 4 = a usage error, a path it cannot read or write, or a run
    book without state
      = do what its one line on stderr says -> run the command again
```

## Terms

- executor: the agent that runs the plan, a fresh instance holding the plan and the files it names, and none of the conversation
- run book: the directory that holds one plan, as `plan.md`, with `state.json` for the script's records, `artifacts/` for working files, `logs/` for logs, and one file per worker
- plan: the file `plan.md` in the run book, the one place the plan is written and changed
- plan-mode file: the file the harness names in its plan mode message once plan mode is on. ExitPlanMode shows that file to the user and takes no plan text of its own
- line: one record about the plan, kept in the run book's state and written by `runbook line add`. Each has a kind, such as intent, story, unit, or contract, and the id the command prints. `artifacts/readiness.md` shows every line
- topic: one subject the work changes, named in the few words a person would use to ask for it or to review it alone, such as "the bucket's refill rule" or "the install section of the README". Two changes share a topic only where one such name covers both without the word "and", and both serve the same story
- work unit: one topic's change that makes one commit, which passes its checks with no other unit's work present. Two topics are two units, even where one commit could hold both
- boundary: a place where the change meets code it leaves alone, or where two units meet
- contract: what both sides of a boundary rely on, such as a signature, a type, or a file format; fixed where the plan states it in full, open where only the work can show it
- foundation: work that, done ahead, sets up what later work needs or takes effort out of it: another unit waits on it, or two or more units would each settle it alone
- isolation guarantee: each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks. The plan states the guarantee, and the installing setup provides the mechanism that keeps it
- plan-changing fork: a choice whose result could change the plan's next steps
- pass: one of the eight stages of the planning loop below
- judge item: a condition `runbook next` prints under `judge`, which only a reader can test. It is settled once you have tested it on the text it names and it holds, after a repair where it failed
- reading: one meaning the request can hold for the problem the work solves or the result the user expects
- delegate: an agent you start, which reports to you
- spawning tool: a tool in your own tool list that starts another agent, a deferred tool counted
- whoever started you: the user, where you are the session's main agent; otherwise the agent whose prompt you run under
- subplan: a plan for one part of a larger plan, written by a planner that another planner started, in a run book nested inside that planner's run book
- asking tool: AskUserQuestion, the tool that puts questions to the user as a dialog and returns their answers
- asking call: one AskUserQuestion call, holding from one to four questions
- show: print in your own message text, outside every tool call

## Standing through every pass

Until approval, write only inside the run book, and only through `runbook` commands. The plan-mode file receives the plan by the loop Publish the plan and by nothing else. Work the user asks for mid-planning is the one exception, and the loop Sort a request carries it out.
Write each pass's results as lines when they arrive, and gather only what an open line or step 5 of the align pass asks for.
Whenever what the pass waits on changes, record it with `runbook pass --runbook [rb] --to [the pass in progress] --waits [value]`. The value is one of `nothing`, `answer:user`, `answer:caller`, `delegate:[a note]`, `mission:[the id of the mission's side line]`, and `subplans`.
Planning that was interrupted resumes at the pass `runbook status --runbook [rb]` prints, on what its `waits` names.
Where a message arrives mid-pass that asks for anything other than an answer to what the pass put to its sender, run Sort a request before the pass's next step.
Where plan mode is on and the harness refuses a `runbook` command that writes, ask the user to lift plan mode, carry on with every step that writes nothing, and hold each write until it is lifted.
Two acts belong to the session's main agent alone: entering plan mode, and asking a person. Where another agent started you, your questions go to whoever started you, and your plan goes back to them by the first arm of the exit pass.

### Lines

`runbook line add --runbook [rb] --kind [kind]` takes these fields, each required unless bracketed, and prints the new line's id.

```text
intent          --text
story           --text --done-when
size            --question [repos, sessions, subplans, or isolation] --answer --fact
tool            --job --text
decision        --text --source [said, shown, or inferred] [--status]
known           --text --source --read-on [the date]
assumed         --text --evidence
must-verify     --text --check
must-determine  --text
contract        --name --status [fixed or open] --boundary
unit            --name --changes --owns [a path, or path#region]...
                [--provides contract...] [--consumes contract...]
                [--waits 'unit: what it needs'...]
side            --text
```

`runbook line set --runbook [rb] [id]` changes a line, and `runbook line drop --runbook [rb] [id]` removes one. Three changes of status carry more with them.

- An intent line set to `--status confirmed` takes `--by [who confirmed, and their words]`.
- A must-verify line set to `--status checked` takes `--known-text [what the check showed] --source [where]`, and the command writes the known line.
- A must-determine line set to `--status answered` takes the answer as its decision, and the command writes the decision line. `runbook line set --help` names the flags that carry it.

## The run book

Every plan has a run book, a plan with one unit included.

### Open the run book

Entered: step 1 of the align pass calls it.

1. Take the first arm that fits.

   ```text
   open
     | your prompt names a run book created for you, as a subplan's prompt does
         = that path is [rb] -> run runbook status --runbook [rb] -> step 3
     | otherwise
         = step 2
   ```

2. Choose the plan name once: a few words that name the work, lowercase, joined by hyphens, matching `[a-z0-9][a-z0-9-]*`. Run this command from a directory inside the repository the work changes, or with `--cwd [a path inside it]`. Run again under the same name, it adds what is missing and leaves each existing file as it is.

   ```bash
   runbook init --home "${user_config.runbook_home}" --data "${CLAUDE_PLUGIN_DATA}" --plan-name [plan name]
   ```

3. Take `[rb]` from the `runbook` field of the JSON the command prints, and use that path in every later command.

Recurses: never.
Ends: the command exited 0, and you hold the run book's absolute path.
Next: the step that called it.

### Publish the plan

Entered: the third arm of the exit pass calls it.

1. Enter plan mode where it is off. Take the plan-mode file's path from the harness's plan mode message.
2. Run `runbook publish --runbook [rb] --to [the plan-mode file]`. It runs the lint first and copies `plan.md` byte for byte only where the lint passes. Exit 0 says the lint passed and the two files hold the same bytes.
3. Call ExitPlanMode.

```text
publish
  | it exits 1
      = change plan.md with runbook edit until each problem its JSON names
        is gone -> step 2 again
  | the harness refuses the command
      = run runbook lint --runbook [rb] until it exits 0 -> run runbook read
        --runbook [rb] --file plan.md -> Write to the plan-mode file every
        character below the blank line, in the same order, with nothing
        added, cut, or reworded -> run runbook check --runbook [rb] --to
        [the plan-mode file] until it exits 0 -> step 3
```

In that second arm, `check` exiting 0 records the plan as published, as `publish` does.

The plan-mode file holds a copy and is changed by these steps alone. Every change to the plan goes into `plan.md`, and this loop then runs again.

Recurses: never.
Ends: `publish` or `check` exited 0, and ExitPlanMode returned.
Next: the exit pass's Next line.

## Asking the user

Put every question to the user in an asking call, in every pass. Message text carries what you show and report, and ends with no question to the user, a numbered list of open questions included. Only the third arm of the align pass's answer guard, for a session whose tool list holds no AskUserQuestion, puts a question in message text.

- Write each question to stand alone, naming the items it asks about and the evidence it rests on, each by path. The dialog can cover the message text before it, so the question and its options are all the user is sure to see.
- Put an artifact a question reviews, the intent and story lines for one, in the `preview` field of each option that accepts it.
- Put every question open at the same moment into one asking call. With more than four open, send the four whose answers decide the most, then the rest in the next call.
- Where a skill in the session's skill list words questions, send its wording in an asking call.
- A plan's approval goes through ExitPlanMode alone, as the exit pass states.

## Loops the passes call

Each loop below has a name. A pass, a reference, or another skill runs one by naming it.

### Sort a request

Entered: during any pass, the user or whoever started you asks for something other than an answer to what the pass put to them: a fix on the side, work to do before the rest, or a change to the work itself.

1. Run `runbook status --runbook [rb]`, and note the pass and the `waits` it prints.
2. Sort the request by the first arm that fits.

   ```text
   sort request
     | it changes what the work is: the intent line or a story line would
       read differently with it
         = write it into those lines with runbook line set, the intent line
           set to --status open -> runbook pass --runbook [rb] --to align
     | it is foundation for this plan: a later unit would build on its result,
       or wait on it
         = pre-foundational -> add a side line for it -> run Delegate a
           mission on it now
     | no path it names appears in a unit line's owns or in a known line
         = side work -> add a side line for it -> run Delegate a mission on it
           now, on paths no planned unit owns
     | otherwise
         = ask its sender which of the three it is, by the align pass's answer guard
   ```

3. Show which arm the request took, and the pass planning resumes at.

Recurses: where a further request arrives while a mission is out, run this loop on it.
Ends: the request stands in the lines, as changed intent or story lines or as a side line.
Next: after the first arm, the align pass. After any other arm, the pass step 1 noted, at the step it had reached.

### Delegate a question

Entered: a pass needs a read, a check, a measurement, or research. Take the first arm that fits.

```text
question
  | your tool list holds no spawning tool, or the whole of it fits one
    tool call
      = do it yourself -> step 3
  | it names two or more repositories
      = one delegate per repository, by steps 1 to 3
  | otherwise
      = one delegate, by steps 1 to 3
```

1. State the question, what counts as an answer, the sources to start from, and the form of the return: findings, each with its path and line, its URL, or the command that showed it; or an explanation with its sources.
2. Start the delegate on the smallest model your spawning tool offers wherever every step it takes is written in its prompt, and otherwise on the model you run on. Start the delegates of every question open at the same moment in one message. Run in the background each one the pass can go on without, and record the wait with `--waits delegate:[a note]`.
3. On each return, write each cited finding as a known line with its citation, and each finding that arrives without one as a must-verify line.

Recurses: never.
Ends: each question has its known lines or a must-verify line.
Next: the step that called it.

### Delegate a mission

Entered: Sort a request hands it pre-foundational work or side work. Take the first arm that fits.

```text
mission
  | it changes two or more repositories, or it holds two or more topics
      = a subplan -> run runbook init --parent [rb] --plan-name [the part's
        name], which creates the nested run book and prints its path -> run
        runbook show subplans -> run its loop Delegate a subplan with that path
  | your tool list holds no spawning tool
      = do the work yourself by step 1's lines -> step 4
  | otherwise
      = steps 1 to 4
```

1. Write the mission: what it makes true, the paths it may change, the check that shows it done, where it lands, and its report's first line, `landed [SHA] [subject]` or `blocked: [question]`. Pre-foundational work lands on the branch the plan builds on. Side work lands apart from it. Give each mission paths that no other running mission changes.
2. Start one delegate on it, in the background, on the model step 2 of Delegate a question gives.
3. Record the wait with `--waits mission:[the side line's id]`, and carry on at the pass in progress with every step that rests on nothing the mission changes.
4. On its report, show the report's first line, and set its side line to `--status landed` with the SHA and subject. For pre-foundational work, also add a known line with its SHA and what now exists, and replace each known line read from the paths it changed with a must-verify line.

Recurses: never.
Ends: the mission's report stands in the lines.
Next: the pass in progress.

## The passes

Planning runs as a loop of eight passes.

Each pass learns what to read and what is unmet from `runbook next --runbook [rb]`. Its first line names the `pass`, what is `met` and `unmet`, the `judge` items, and the references under `read`. Below that line comes the text of each reference the pass uses now. Read that text whole before the pass's next step, and follow its lines as part of the pass. Where `pass` names another pass than the one you are in, go to that pass.

Each pass closes in two steps. Settle each judge item its `next` printed. Then take the first arm of the pass's Next line that fits, and run `runbook pass --runbook [rb] --to [that pass]`. The pass ends when that command exits 0. On exit 1 its JSON names what is `unmet` and which moves are `legal`. The one exception is the move into the write pass from settle or ask, which `runbook plan new` makes.

### 1. Align

Entered: the skill loads, or a later pass or Sort a request sends the loop here with the intent line set to open.

Act, one step per message, in this order:

1. Run Open the run book.
2. Run `runbook next --runbook [rb]`, and read the text on writing user stories it prints.
3. Add the intent line, and one story line for each topic the request names, from the request's own account of the work. Two topics take two story lines, even where one person wants both for one purpose. Add a story line as well for each different person, situation, and purpose the request names inside one topic. A fix to one behavior carries one story. Hold each answer the request supplies for step 7.
4. Look for AskUserQuestion in your own tool list, a deferred tool counted, add a tool line that says whether the session holds it, and show that.
5. Find the readings. List each phrase in the request that two people could take to mean different code or a different result; each is an open reading. Then run every read, check, and measurement whose result holds under every reading still open, such as each file and source the request names, the state of each check on the branch the work builds on, and what would tell each open reading from the others. Run each by Delegate a question. Bring the result of each one still running into the next asking call. Evidence goes into a question and never answers it, so a reading stays open until the user's answer closes it. The step is done when each of these has run once or runs in the background.
6. Show the intent and story lines, then ask what the work is, every open question in one asking call. With no open reading, ask exactly one question: whether the lines say what the work is. With one or more, ask one question per open reading, with its meanings as the options. Give each question the known lines that bear on it. Each question goes by the first arm that fits:

   ```text
   answer
     | the request states the answer, or states that the user confirms the lines
         = take it as the user's answer
     | a user is in the session, and your tool list holds AskUserQuestion
         = ask in an asking call, with --waits answer:user
     | a user is in the session
         = show that the session holds no AskUserQuestion, then put the
           questions in a message that ends the turn, with --waits answer:user
     | otherwise, another agent having started the run or the request saying
       that nobody answers
         = record --waits answer:caller -> send the lines and the open
           questions to whoever started the run, by message where your tool
           list holds a message tool and as your output otherwise -> stop,
           and write nothing further until an answer arrives
   ```

7. Write each answer into the lines with `runbook line set`, and show the changed lines again. Repeat steps 5 to 7 until the user confirms the lines as last shown, running in step 5 only what an answer opened. Then set the intent line to `--status confirmed --by [who confirmed, and their words]`, and show both.

Ask here only what the work is. Every question of approach, of a tradeoff, of how the result behaves, or of a fact only the user holds waits as a must-determine line for the ask pass.
While the intent line reads open, write no size, unit, or contract line and no plan text, and run nothing whose result holds under only one open reading.
Open each later message that presents the plan with the confirmed lines and who confirmed them.

Ends: `runbook pass --runbook [rb] --to size` exits 0, which takes a confirmed intent line and one story line or more. Next: size.

### 2. Size

Entered: align ends, or gather sends the loop here.

This pass asks only what you hold before units are cut. How many units the plan has, who works it, and whether its workers need isolation are read from the script after the gather pass cuts the units, and are never yours to estimate here.

Act:

1. Run `runbook next --runbook [rb]`.
2. Answer each question below by the first arm that fits, and add a size line for each, with the count or the quoted words that decided it as its `--fact`.

   ```text
   repos    | count the repositories that hold a file the story lines or the
              known lines name as changing: the count is 1, or no file is
              named yet
                = one repository
            | the count is 2 or more = a block each
   sessions | a story line or a known line names an event outside the
              session that the work waits on, such as a deploy, a review,
              or another person's act
                = a handoff
            | otherwise = one session
   subplans | the request's own words name a part as a plan, a phase, or an
              initiative of its own
                = a subplan for that part
            | the run book holds no unit line, and a group of 2 or more
              story lines names no file, module, or contract that a story
              line outside the group names, with 1 or more story lines
              outside it
                = a subplan for that group of story lines
            | the run book holds unit lines, and 4 or more of them serve
              one story line
                = a subplan for those units
            | otherwise = one plan
   ```

   A unit serves the story whose "Done when" its change makes true, and a unit that serves two stories counts toward neither.

3. For each subplan, run `runbook init --parent [rb] --plan-name [the part's name]` once. That one command creates the part's run book nested inside yours, records it in your state as out, and prints its path, which goes into its planner's prompt.
4. Run `runbook next --runbook [rb]` again. It now prints whole each reference a size answer routes: the text on several repositories, on several sessions, and on subplans. Read each, and take each step it gives this pass, the loop Delegate a subplan for one.

On a later entry, change a size line whose answer differs with `runbook line set`, and run step 3 only for a subplan that `runbook status` does not list.

Ends: `runbook pass --runbook [rb] --to gather` exits 0. Next: gather.

### 3. Gather

Entered: size ends, or a later pass sends the loop here.

Act, in this order:

1. Find the tools, once per repository the plan changes: run `runbook tools --repo [a path in the repository] --runbook [rb]`, which adds a tool line per finding. Read your own tool, skill, and agent lists for a tracker, a memory store, a simplify skill, and a coordinator agent, one whose description claims running an approved plan, and add a tool line for each one found.
2. Run `runbook next --runbook [rb]`. On this pass's first call it prints the text on cutting units whole, and the text on tool leverage where a tool line names a tool other than the asking tool. Read both before step 4.
3. Run the reads and checks that settle each must-verify line and each assumed line, each by Delegate a question. Set each must-verify line to `--status checked` with what its check showed.
4. Cut the units by topic, before anything counts them. Name each topic the request and its story lines hold, one per line, and split a name that needs the word "and" into two. Add one unit line or more per topic, each with the paths and regions it owns. The unit lines number at least the topics. For each subplan `runbook status` lists, drop each unit line of the work it holds with `runbook line drop`, add one unit line named for the subplan, which stands for it, and point each wait on that work at that line.
5. Look for foundation: each step that, done ahead, sets up what later steps need or takes the most effort out of them. Give each a unit line of its own, with a `--waits` on it in each unit that builds on it.
6. Add a contract line for each boundary the change meets, with one unit as with many. Read each boundary as it stands, and state what stays, what it becomes, and the data that crosses it.
7. With two or more unit lines, run `runbook waves --runbook [rb]`. On exit 1, change the unit and contract lines its `problems` name and run it again.
8. With two or more unit lines, run `runbook next --runbook [rb]` again. On its first call after a second unit line exists it prints the text on workers and the text on isolated workers whole. Read both, and take each step they give this pass.
9. Run `runbook status --runbook [rb]` and read `worked_by`. `session` says the plan has exactly one unit and no subplan, and the session that holds the approval works it. `coordinator` says a coordinator runs one worker per unit, each with a file of its own. Take the value as it prints.
10. Add the isolation size line by the first arm that fits.

   ```text
   isolation
     | waves printed a widest of 2 or more, and a tool line, a skill in your
       skill list, or the repository's own instructions names what gives
       workers in this setup the isolation guarantee
         = --answer [that mechanism, by its name there]
     | waves printed a widest of 2 or more
         = add a must-determine line that asks which mechanism of this setup
           gives the isolation guarantee, or whether workers run one at a
           time -> add this size line from its answer, in the ask pass
     | otherwise
         = --answer 'one worker at a time'
   ```

11. Run each check the plan will name once, on the branch the work builds on, each by Delegate a question, and add a known line with its result.

Ends: `runbook pass --runbook [rb] --to [the next pass]` exits 0. To settle, that takes no assumed line, no open must-verify line, one unit line or more, and, with two or more, a `waves` run that exited 0 on the unit and contract lines as they now stand.
Next: a unit line owns a path in a repository the repos size line leaves out, or a known line added in this pass names an event outside the session that the work waits on while the sessions size line reads one session, or 4 or more unit lines serve one story line -> size. Otherwise -> settle.

### 4. Settle

Entered: gather ends, or a later pass sends an unknown here.

Act:

1. Run `runbook next --runbook [rb]`.
2. Sort each unknown and each plan-changing fork met so far by the first arm that fits.

   ```text
   settle
     | every result of it stays inside one unit line's owned paths
         = leave it to whoever works that unit
     | only the work observes it
         = a plan arm: the fork written into the plan, with the act under each
           result, and a must-determine line for each act only the user chooses
     | a source or a check not yet run settles it
         = a must-verify line, with the check
     | otherwise, a choice between approaches included
         = a must-determine line, with each approach's tradeoff
   ```

Ends: the command of the Next arm taken exits 0. Next: one must-verify line or more is open -> `runbook pass --runbook [rb] --to gather`. One must-determine line or more is open -> `runbook pass --runbook [rb] --to ask`. Otherwise -> the write pass, entered by its step 1.

### 5. Ask

Entered: settle ends with a must-determine line open.

Act:

1. Run `runbook next --runbook [rb]`.
2. Put the open must-determine lines to the user in grouped rounds, one asking call per round, each with its evidence by path, each question by the answer guard of the align pass.
3. Set each line to `--status answered` with its answer, which writes its decision line. A question the request directs you to settle yourself is answered by you, with `inferred` as the decision's source and your reason in its text.

Ends: the command of the Next arm taken exits 0. Next: an answer changed the text of the intent line or a story line -> `runbook pass --runbook [rb] --to align`. An answer added a must-verify or must-determine line, or contradicts a known line -> `runbook pass --runbook [rb] --to settle`. Otherwise -> the write pass, entered by its step 1, which takes no open must-determine line.

### 6. Write

Entered: settle or ask ends with no must-verify and no must-determine line open, by step 1 below; or verify sends the loop here with `runbook pass --runbook [rb] --to write`.

Act, in this order:

1. Run `runbook plan new --runbook [rb]`. From settle or ask it moves the pass to write. It writes `plan.md` from the template of the form the unit lines select, lean for a plan the session works and brief otherwise, with the run book's path and the Run line filled, and prints `form` and `worked_by`. Where `plan.md` exists, it stays as it is.
2. Run `runbook next --runbook [rb]`. It prints the text on plan lines whole, the Write section of each reference a size answer routed, and the example plan for this plan's form. Read all of it before step 4.
3. Where `worked_by` reads `coordinator`, run `runbook file new --runbook [rb] --name [file name] --reader [the worker's roster name] --unit [the unit's name]` once per unit, and once per agent that answers a question and changes no file, without `--unit`. Name each file by the first arm that fits.

   ```text
   file name
     | the agent answers a question and changes no file = agent-[its name].md
     | the isolation size line names a mechanism = lane-[the unit's name].md
     | otherwise = unit-[the unit's name].md
   ```

4. Fill `plan.md` and each worker file. Read each with `runbook read`, replace each square-bracketed string with what it describes, leave an empty part out with its heading, and write the whole file back with `runbook put`. Make every later change with `runbook edit`. Follow each line the text of step 2 gives this pass.
5. Run `runbook lint --runbook [rb]`. On exit 1, repair each problem it names with `runbook edit` and run it again.

Ends: `runbook pass --runbook [rb] --to [the next pass]` exits 0; to verify, that takes a lint that passes. Next: this pass added a must-verify or must-determine line, for an unknown or a plan-changing fork that writing met -> settle. Otherwise -> verify.

### 7. Verify

Entered: write ends.

Act, in this order:

1. Run `runbook next --runbook [rb]`. It prints the Verify section of each reference a size answer routed, and the judge items. Take each step the text gives this pass.
2. Have each source a known line cites read again at the head of the branch the work builds on, and each open branch and pull request listed that changes a path a unit line owns, each by Delegate a question. Bring each known line's `--read-on` date up to the reread.
3. Read the plan with `runbook read --runbook [rb] --file plan.md` as its executor would, holding nothing else, and test each of these on its text.
   - Each target outcome matches its confirmed story line, and its subject is a person.
   - Each contract the change meets is stated in full.
   - Each line is one the executor acts on, two or more agents rely on, or the approval rests on.
4. Run `runbook lint --runbook [rb]`.

Ends: `runbook pass --runbook [rb] --to [the next pass]` exits 0; to exit, that takes a lint that passes.
Next: a reread source differs from its known line, or an open branch or pull request changes a path a unit line owns -> gather, with each such known line replaced by a must-verify line. A test of step 3 fails, a judge item fails, or the lint exits 1 -> write. Otherwise -> exit.

### 8. Exit

Entered: verify ends with every check passing.

Act: run `runbook next --runbook [rb]`, then take the first arm that fits.

```text
exit
  | another agent started you, runbook status lists no subplan whose status
    is out, and no delegate you started still runs
      = run runbook return --runbook [rb] where your prompt named a run book
        created for you, and runbook lint --runbook [rb] otherwise -> on exit
        0, send whoever started you the run book's absolute path, the plan's
        Goal line, each contract at the plan's edge by name, and each
        question still open, by message where your tool list holds a message
        tool and as your output otherwise -> stop, with plan mode and
        ExitPlanMode left to the session's main agent
  | runbook status lists a subplan whose status is out, or a delegate you
    started still runs
      = record --waits subplans or --waits delegate:[a note] -> wait for
        each to return -> write what it returned into the lines -> take
        this guard again
  | otherwise
      = run Publish the plan
```

Ask for a plan's approval only through ExitPlanMode.

Ends: whoever started you holds the run book's path, or ExitPlanMode returns.
Next, by what ExitPlanMode returned:

```text
return
  | a rejection whose feedback changes the intent line or a story line
      = runbook pass --runbook [rb] --to align
  | any other rejection
      = runbook pass --runbook [rb] --to settle, with the feedback as the
        unknowns it raises
  | approval
      = run runbook approve --runbook [rb] -> on exit 1, the plan changed
        since it was published, so run Publish the plan again -> on exit 0,
        run runbook next --runbook [rb], which prints the text on handing
        the plan over -> hand the plan over by it
```

A change the user asks for after approval reopens planning with `runbook pass --runbook [rb] --to settle --reopen`.
