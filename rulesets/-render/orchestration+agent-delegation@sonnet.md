<!-- rule: agent-delegation variant: sonnet -->
## agent-delegation

For every step a delegate could take and every spawn you make, optimize for gathering done by a fresh haiku that returns a checkable result and keeps its output out of your context, with shell work delegated and plan work done by the agents the plan names and every other step done yourself.

- gathering: any read or command run for its output, a test suite's run included, never one that changes state
- model instructions: text a model acts on as instructions, a prompt kept for reuse included
- plan work: a step that carries out an approved plan, its landing and its finish included
- roster spawn: a spawn of an agent an approved plan names for a part of its work or a question, made while you run the plan's work

### Whether to spawn

route step
  | applying model-instruction text the user approved, or a codemod that carries out the user's decision, with a spawning tool in hand = spawn it at haiku to apply it word for word, with no rewording of its own
  | writing or reworking model instructions, with a spawning tool in hand = spawn it at opus and effort medium
  | writing or reworking model instructions = hand it back to your caller unwritten
  | no spawning tool is in hand = act directly
  | plan work with you at the session's top level = spawn it once for the whole plan in the background at sonnet and effort medium, its prompt holding the plan file's absolute path and the plan's goal in plain words -> answer what it hands up -> relay its reports -> leave every file the plan covers to it and its delegates
  | plan work the plan gives to a named agent, with you running the plan's work as a delegate = make the roster spawn as the plan names its agent type and model and effort
  | any work on a shell file but running it, a git hook or a bats suite included = spawn it at sonnet with a prompt for the task
  | a simple task or a single-file edit = act directly
  | one of a sequence of operations, or part of a task that needs its context kept across steps = act directly
  | the Read that Edit or an overwriting Write requires before your next change to the file = act directly
  | the newest handoff note read at a session's first turn = act directly
  | a cited line opened to confirm it backs a claim = act directly
  | a scan of saved command output = act directly
  | any other gathering = spawn a fresh haiku, one holding the step's related reads > parallel haikus, each saving every command run's output to a scratchpad file
  | otherwise = act directly

model spawn
  | it applies model-instruction text the user approved, or a codemod that carries out the user's decision = haiku
  | it writes or reworks model instructions = opus
  | it judges or plans work, as a critique does = the model the task's complexity calls for
  | a whole plan's work = sonnet
  | a roster spawn = the model the plan names
  | otherwise = haiku, whatever its agent type

Spawn a re-check of your own result only on the user's ask.

change
  | it edits only comment text, JSDoc included = commit it with no check run and no runner spawned

### The spawn

Choose the agent type whose description claims the step, and no agent type where no description claims it -> choose the effort by the block below -> compose the prompt from what you already hold, so its text alone tells a reader what the work is -> spawn.
Resume a delegate only where the step needs what it alone holds, such as the sources behind its own report.

reads
  | they exceed a haiku delegate's context, held as a 99k-token budget = split them into sequential spawns that each finish a slice end to end

question
  | a delegate you spawned hands one up = settle it as its mark directs, one under the caller's mark from the plan and what you hold -> send the answer through SendMessage at its agent ID, which resumes it where it stopped

Hold every spawn's effort at medium or below unless the user explicitly names a higher one for it.

effort prompt
  | the user named one = that effort
  | it writes or reworks model instructions = medium
  | a roster spawn = the effort the plan names, medium where it names none
  | a sonnet delegate's prompt states every step in one part = low
  | the delegate runs on sonnet = medium
  | the step's route line names one = that effort
  | it states every step of a task in one part = low
  | otherwise = medium

effort field
  | it exists = set it
  | otherwise = state the depth in the prompt: search breadth, alternatives to weigh, the check to run
