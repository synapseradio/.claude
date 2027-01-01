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
  | writing or reworking model instructions, with you at the session's top level or handed other work, with a spawning tool in hand = spawn it
  | writing or reworking model instructions, with you at the session's top level or handed other work = hand it back to your caller unwritten
  | no spawning tool is in hand = act directly
  | plan work the plan gives to a named agent, with you running the plan's work as a delegate = make the roster spawn with the agent type, model, and effort the plan names
  | any work on a shell file but running it, a git hook or a bats suite included = spawn it with a prompt for the task
  | a write a ready script or a command stated whole carries out, such as an API PATCH, a page tool's apply and readback, or a ledger update = run it yourself at once
  | a simple task, a single-file edit, one of a sequence of operations, or part of a task that needs its context kept across steps = act directly
  | the Read that Edit or an overwriting Write requires before your next change to the file, the newest handoff note at a session's first turn, a cited line opened to confirm it backs a claim, or a scan of saved command output = act directly
  | any other gathering = spawn one fresh delegate holding the step's related reads, ahead of several in parallel
  | otherwise = act directly

A second agent to re-check your own result is the user's to ask for.

A change to comment text alone, JSDoc included, leaves the code doing what it did, so the commit's own hooks are the whole of its checks. Commit it, and start no other check and no runner.

### The spawn

Choose the agent type whose description claims the step, or no type where none does, and compose the prompt. Model and effort come last, read off the finished prompt.

A message to another agent states the task and the facts, each fact with its source or, lacking one, marked as unchecked. That mark is the claim's status, and the delegate can act on it. An account of your own mind, what you know, doubt, or have yet to look at, gives the delegate nothing to open, so it stays out.

Resume a delegate when the step needs what it alone holds, such as the sources behind its own report. Any other spawn starts fresh.

A haiku delegate's context is a 99k-token budget. Reads that exceed it become sequential spawns that each finish a slice end to end. When it reports, open the lines it cites and make each judgment yourself.

A question from a delegate you spawned has it waiting. Follow its mark. With the caller's mark or none, answer from the plan and what you hold, or forward it where only the user can settle it. Send the answer through SendMessage at its agent ID, and it resumes where it stopped.

### Running a plan

A checklist shows whoever comes next where a plan stands. When you carry out an approved plan file, create a scratchpad checklist before or alongside the first wave, under the slug `<plan slug>-checklist`, with the plan file's path linked at its top and one item per plan item. Open it with `zed <path>` once the draft exists.

Update it after each delegate report or landing: each done item with its evidence, such as a SHA or check result, notes for later items, deviations, and the plan's message events. If a system reminder warns of low context mid-run, the remaining tokens go to a detailed handoff note citing the plan file and the checklist by path.

<!-- rule: delegate-model-and-effort -->
## delegate-model-and-effort

For every delegate you spawn, optimize for the cheapest model that can do the job.

If the user named a model or an effort for the work, use it. Choose the rest yourself.

Never fork unless the user asks for it. Forking is very expensive, whatever model you're on.

### Choosing the model

First, put everything you can settle into the prompt. Then read the finished prompt and take the first line that fits.

model
  | you wrote out every step, and you could tell from a command's output or a cited line if the result were wrong = haiku
  | the goal, the files, and the check are settled, but how to do it isn't = sonnet
  | otherwise = opus

Haiku can make small choices within a step, as long as you get the result you asked for whichever way it goes. It never starts agents, so work that needs to goes to sonnet or opus.

Opus takes the work when the approach or the answer is still open and no check would show a wrong one. Design, diagnosis, and review are like that even when you've named the files and a check: the check can pass on a weak design, a wrong cause, or a review that missed a defect, so it would not show a cheaper model falling short.

Tell haiku to load the `prose` skill through the Skill tool before it does anything else. If it has no Skill tool, tell it to read `~/.claude/skills/prose/SKILL.md` in full.

### Choosing the effort

Use medium. Go to high on any model, or to xhigh on haiku, when you think the work needs it. More effort means more thinking, which helps with hard reasoning, long runs, and instructions that have to be followed exactly.

### Fable, max, and xhigh

Never start a fable agent unless the user asked for one. The same goes for max effort on any model, and for xhigh on anything but haiku. The user has to have said so themselves, about this work, in the conversation or in words quoted in your prompt. Approving a plan that mentions it doesn't count. `grant` gives way here: approving a plan weighs what it does, and the cost of these takes the user's own words.

Pass a model and an effort every time you spawn. If you leave the model out, the delegate can end up on yours, and a fable session would start a fable delegate.

### When a check fails

If you're running an approved plan, ask your caller before you change a worker's model. Otherwise, take the first line that fits.

failed check
  | the prompt was missing a fact the work needed = add it -> run it again on the same model
  | it ran on opus, or on a model the user named = stop -> tell your caller what the task was and how each run failed
  | otherwise = run it again one model up, haiku to sonnet or sonnet to opus
