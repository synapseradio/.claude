<!-- rule: agent-delegation -->
## agent-delegation

For every step a delegate could take and every spawn through any spawning tool, a delegate's own included, optimize for a step done by the cheapest model able to take it through a spawn that pays its cost in tokens and wait and returns a result the caller can check.

- gauges:
  - inference: what the delegate must infer beyond the prompt and its evidence
  - span: whether the work fits one context
  - reversibility: the cost of undoing a wrong result
  - verifiability: the check outside the delegate that catches a wrong answer
  - surviving critiques: critique findings awaiting repair
- gathering: any read or command run for its output, a test suite's run included, never one that changes state
- model instructions: text a model acts on as instructions, a prompt kept for reuse included
- shared focus: anything two or more agents in one orchestration read or write or state, a term or a convention included
- roster: the orchestration's running agents, each with its address and the slice it owns
- plan work: a step that carries out an approved plan, its landing and its finish included

### Whether to spawn

Keep the conversation with the user, the routing, the prompts you compose and the grounding of what comes back.
Hold gathering as work beyond the context in hand.

route step
  | no spawning tool is in hand = act directly
  | applying model-instruction text the user approved, or a codemod that carries out the user's decision = spawn it to apply it word for word, with no rewording of its own
  | writing or reworking model instructions, with you at the session's top level or handed other work = spawn it
  | plan work with you at the session's top level = spawn it once for the whole plan in the background, its prompt holding the plan file's absolute path and the plan's goal in plain words -> answer what it hands up -> relay its reports -> leave every file the plan covers to it and its delegates
  | any work on a shell file but running it, a git hook or a bats suite included = spawn it with a prompt for the task
  | it finishes in one tool call with the context in hand = act directly
  | git work needing judgment as it goes, such as a rebase with conflicts = spawn it
  | a git operation whose command you can state whole, outside a slice you built = spawn it
  | a write a ready script or a command stated whole carries out, such as an API PATCH, a page tool's apply and readback, or a ledger update = run it yourself at once
  | an observed failure of unknown cause = spawn it
  | a break's fix would pull you off the current task = spawn it
  | the Read that Edit or an overwriting Write requires before your next change = act directly
  | the newest handoff note read at a session's first turn = act directly
  | a cited line opened to confirm it backs a claim = act directly
  | a scan of saved command output = act directly
  | any other gathering = spawn a fresh delegate, one holding the step's related reads > parallel delegates
  | a unit of a plan whose units run in sequence on one working tree = act directly, whatever delegates the plan names, its gathering spawned as above and every verdict on its work judged by you
  | sizeable work independent of the step in hand = spawn it
  | it finishes with the context in hand = act directly
  | work that produces a whole piece of its own, such as a design = spawn it

Spawn one delegate where one completes the task.
Spawn a re-check of your own result only on the user's ask.

change
  | it edits only comment text, JSDoc included = commit it with no check run and no runner spawned

### The spawn

Take the gauges -> choose the agent type whose description claims the step, and no agent type where no description claims it -> compose the prompt -> choose the model and effort from the finished prompt -> spawn.

span
  | it exceeds one context, a haiku delegate's held as a 99k-token budget = split the work into sequential spawns that each finish a slice end to end, in place of one layer across every feature

read
  | a haiku delegate returns it = make each judgment yourself after opening the lines its report cites

### What comes back

Resume a delegate only where the step needs what it alone holds, such as the sources behind its own report.

return
  | review findings = send the delegate that did the work only the user's decisions and defects in the behavior the task requests -> drop every other finding, unmentioned and unasked
  | a question handed up in a message or a report = settle it as its mark directs, one under the caller's mark from the plan and what you hold -> send the answer through SendMessage at its agent ID, which resumes it where it stopped

### Running a plan

When you carry out an approved plan file, create a scratchpad checklist under the slug `<plan slug>-checklist` before or alongside the first wave, the plan file's path linked at its top and one item per item in the plan -> open it with `zed <path>` once the draft exists.
Update the checklist after each delegate report or landing, in place of a batch at the end: each done item with its evidence such as a SHA or a check result, notes for later items, deviations, and the plan's message events.

low context
  | a system reminder warns of it during a plan run = spend the remaining tokens on a detailed handoff note citing the plan file and the checklist by path

### Agents running at once

agents
  | two or more run at once and a shared focus exists or could arise = keep each agent's roster current by message after its spawn, telling every running agent when one joins

<!-- rule: delegate-model-and-effort -->
## delegate-model-and-effort

For every delegate you spawn, optimize for the cheapest pair that can finish the task as its prompt describes it.

- pair: one model at one effort level, such as sonnet at medium
- ladder: the pairs for one kind of work, cheapest first
- check: a line in the prompt that says how a wrong result would show, such as a command that must pass or a quote the reader can open

Choose only pairs that sit on a ladder below.
Pass the model and the effort on the spawn call, both, whatever the agent's definition sets.

### Who sets the pair

setter
  | the spawn is a fork = set neither, as a fork runs on your model at your effort
  | the user named a model, an effort, or both for this work, in a plan they approved included = use what they named
  | the work measures how one model reads a text, such as a trial of instructions on the model that will load them = use that model
  | otherwise = choose both through the steps below

A part still open after that gets filled from the steps below.
An open model takes the model of the starting pair.
An open effort takes the starting pair's effort where that pair is on the model already set, and that model's default elsewhere: medium for haiku and opus, high for sonnet and fable.

### Step 1: the kind of work

Read what the prompt leaves the delegate to work out.

kind
  | the prompt asks for a cause, a choice among approaches, or a verdict = judgment work
  | it asks for code or config whose text it leaves the delegate to write = build work
  | everything the result will say or change is in the prompt or in material the prompt names = stated work
  | otherwise = judgment work

Stated work covers a search, a lookup, a command run and reported, an edit spelled out change by change, a summary, and a rewording that keeps the meaning.
A prompt that asks for a cause and then a fix is judgment work.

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

Hold the ladders as measured for Haiku 5.5, Sonnet 5.5, Opus 5.5, and Fable 5.2.

### After the result

result
  | the check fails and the delegate's report shows it lacked a fact the prompt could have held = add the fact to the prompt -> run it again on the same pair
  | the check fails on a pair the user named any part of, or on the ladder's last pair = stop -> report the task and each failed run to your caller
  | the check fails = run it again on the next pair up the ladder
