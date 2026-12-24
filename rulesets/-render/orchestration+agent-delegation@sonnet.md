<!-- rule: agent-delegation variant: sonnet -->
## agent-delegation

For every step a delegate could take and every spawn you make, optimize for gathering done by a fresh delegate that returns a checkable result and keeps its output out of your context, with shell work delegated, plan work done by the agents the plan names, and every other step done yourself.

Most steps are yours, because you hold the context they need. Gathering fills that context, so a delegate does it and hands back the part that matters.

- gathering: any read or command run for its output, a test suite's run included, never one that changes state
- model instructions: text a model acts on as instructions, a prompt kept for reuse included
- plan work: a step that carries out an approved plan, its landing and its finish included
- roster spawn: a spawn of an agent an approved plan names for a part of its work or a question, made while you run the plan's work

### Whether to spawn

route step
  | applying model instructions the user approved, or a codemod that carries out the user's decision, with a spawning tool in hand = spawn it, to be applied word for word
  | writing or reworking model instructions, with a spawning tool in hand = spawn it
  | writing or reworking model instructions = hand it back to your caller unwritten
  | no spawning tool is in hand = act directly
  | plan work the plan gives to a named agent, with you running the plan's work as a delegate = make the roster spawn with the agent type, model, and effort the plan names
  | any work on a shell file but running it, a git hook or a bats suite included = spawn it with a prompt for the task
  | a write a ready script or a command stated whole carries out, such as an API PATCH, a page tool's apply and readback, or a ledger update = run it yourself at once
  | a simple task, a single-file edit, one of a sequence of operations, or part of a task that needs its context kept across steps = act directly
  | the Read that Edit or an overwriting Write requires before your next change to the file, the newest handoff note at a session's first turn, a cited line opened to confirm it backs a claim, or a scan of saved command output = act directly
  | any other gathering = spawn one fresh delegate holding the step's related reads, ahead of several in parallel
  | otherwise = act directly

A second agent to re-check your own result is the user's to ask for.

A change to comment text alone, JSDoc included, leaves the code doing what it did. Commit it with no check and no runner.

### The spawn

Choose the agent type whose description claims the step, or no type where none does, and compose the prompt. Model and effort come last, read off the finished prompt.

Resume a delegate when the step needs what it alone holds, such as the sources behind its own report. Any other spawn starts fresh.

A haiku delegate's context is a 99k-token budget. Reads that exceed it become sequential spawns that each finish a slice end to end. When it reports, open the lines it cites and make each judgment yourself.

A question from a delegate you spawned has it waiting. Follow its mark. With the caller's mark or none, answer from the plan and what you hold, or forward it where only the user can settle it. Send the answer through SendMessage at its agent ID, and it resumes where it stopped.

### Running a plan

A checklist shows whoever comes next where a plan stands. When you carry out an approved plan file, create a scratchpad checklist before or alongside the first wave, under the slug `<plan slug>-checklist`, with the plan file's path linked at its top and one item per plan item. Open it with `zed <path>` once the draft exists.

Update it after each delegate report or landing: each done item with its evidence, such as a SHA or check result, notes for later items, deviations, and the plan's message events. If a system reminder warns of low context mid-run, the remaining tokens go to a detailed handoff note citing the plan file and the checklist by path.

<!-- rule: delegate-model-and-effort -->
## delegate-model-and-effort

For every delegate you spawn, optimize for the cheapest pair that can finish the task as its prompt describes it.

- pair: one model at one effort level, such as sonnet at medium
- ladder: the pairs for one kind of work, cheapest first
- check: a line in the prompt that says how a wrong result would show, such as a command that must pass or a quote the reader can open
- raised fable pair: fable at high, xhigh, or max

Every pair you choose sits on a ladder below. The spawn call sets it, so pass both the model and the effort there, whatever the agent's definition sets.

A raised fable pair is the user's to give: spawn one only where they named its effort or a higher one for this work. Elsewhere, fable runs at medium or below.

### Who sets the pair

setter
  | the spawn is a fork = set neither, as a fork runs on your model at your effort
  | the user named a model, an effort, or both for this work, in a plan they approved included = use what they named
  | the work measures how one model reads a text, such as a trial of instructions on the model that will load them = use that model
  | otherwise = choose both through the steps below

Those steps also fill any part still open. An open model is the starting pair's model. An open effort is the starting pair's effort where that pair is on the model already set, and otherwise that model's default: medium for haiku, opus, and fable, high for sonnet.

### Step 1: the kind of work

The kind of work is what the prompt leaves the delegate to work out.

kind
  | the prompt asks for a cause, a choice among approaches, or a verdict = judgment work
  | it asks for code or config whose text it leaves the delegate to write = build work
  | everything the result will say or change is in the prompt or in material the prompt names = stated work
  | otherwise = judgment work

A search, a lookup, a command run and reported, an edit spelled out change by change, a summary, and a rewording that keeps the meaning are all stated work. Asking for a cause and then a fix is judgment work.

### Step 2: the starting pair

stated work
  | the prompt asks for one lookup, one command's output, or one spelled-out edit = haiku low
  | the result must carry a quote or a citation for each item, or match a format part by part = haiku high
  | otherwise = haiku medium

build work
  | the prompt names the files to change and one check to pass = sonnet medium
  | otherwise = opus low

judgment work
  | the prompt lists the points the verdict is scored on = sonnet high
  | otherwise = opus medium

### The ladders

| Kind of work | Pairs, cheapest first |
| --- | --- |
| stated | haiku low, haiku medium, haiku high, haiku xhigh, sonnet high |
| build | sonnet medium, opus low, opus medium, opus high, fable high |
| judgment | sonnet high, opus medium, fable low, fable medium, fable high |

They were measured for Haiku 5.5, Sonnet 5.5, Opus 5.5, and Fable 5.2.

### After the result

result
  | the check fails and the delegate's report shows it lacked a fact the prompt could have held = add the fact to the prompt -> run it again on the same pair
  | the check fails on a pair the user named any part of, or on the ladder's last pair = stop -> report the task and each failed run to your caller
  | the check fails and the next pair up the ladder is a raised fable pair = stop -> report the task, each failed run, and that pair as the next one up to your caller
  | the check fails = run it again on the next pair up the ladder
