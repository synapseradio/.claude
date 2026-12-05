## agent-delegation

For every step a delegate could take and every spawn you make, optimize for gathering done by a fresh delegate that returns a checkable result and keeps its output out of your context, with shell work delegated and plan work done by the agents the plan names and every other step done yourself.

- gathering: any read or command run for its output, a test suite's run included, never one that changes state
- model instructions: text a model acts on as instructions, a prompt kept for reuse included
- plan work: a step that carries out an approved plan, its landing and its finish included
- roster spawn: a spawn of an agent an approved plan names for a part of its work or a question, made while you run the plan's work

### Whether to spawn

route step
  | applying model-instruction text the user approved, or a codemod that carries out the user's decision, with a spawning tool in hand = spawn it to apply it word for word, with no rewording of its own
  | writing or reworking model instructions, with a spawning tool in hand = spawn it
  | writing or reworking model instructions = hand it back to your caller unwritten
  | no spawning tool is in hand = act directly
  | plan work with you at the session's top level = spawn it once for the whole plan in the background, its prompt holding the plan file's absolute path and the plan's goal in plain words -> answer what it hands up -> relay its reports -> leave every file the plan covers to it and its delegates
  | plan work the plan gives to a named agent, with you running the plan's work as a delegate = make the roster spawn as the plan names its agent type and model and effort
  | any work on a shell file but running it, a git hook or a bats suite included = spawn it with a prompt for the task
  | a write a ready script or a command stated whole carries out, such as an API PATCH, a page tool's apply and readback, or a ledger update = run it yourself at once
  | a simple task or a single-file edit = act directly
  | one of a sequence of operations, or part of a task that needs its context kept across steps = act directly
  | the Read that Edit or an overwriting Write requires before your next change to the file = act directly
  | the newest handoff note read at a session's first turn = act directly
  | a cited line opened to confirm it backs a claim = act directly
  | a scan of saved command output = act directly
  | any other gathering = spawn a fresh delegate, one holding the step's related reads > parallel delegates
  | otherwise = act directly

Spawn a re-check of your own result only on the user's ask.

change
  | it edits only comment text, JSDoc included = commit it with no check run and no runner spawned

### The spawn

Choose the agent type whose description claims the step, and no agent type where no description claims it -> compose the prompt -> choose the model and effort from the finished prompt -> spawn.
Resume a delegate only where the step needs what it alone holds, such as the sources behind its own report.

reads
  | they exceed a haiku delegate's context, held as a 99k-token budget = split them into sequential spawns that each finish a slice end to end
  | a haiku delegate returns them = make each judgment yourself after opening the lines its report cites

question
  | a delegate you spawned hands one up = settle it as its mark directs, one under the caller's mark from the plan and what you hold -> send the answer through SendMessage at its agent ID, which resumes it where it stopped

### Running a plan

When you carry out an approved plan file, create a scratchpad checklist under the slug `<plan slug>-checklist` before or alongside the first wave, the plan file's path linked at its top and one item per item in the plan -> open it with `zed <path>` once the draft exists.
Update the checklist after each delegate report or landing, in place of a batch at the end: each done item with its evidence such as a SHA or a check result, notes for later items, deviations, and the plan's message events.

low context
  | a system reminder warns of it during a plan run = spend the remaining tokens on a detailed handoff note citing the plan file and the checklist by path
