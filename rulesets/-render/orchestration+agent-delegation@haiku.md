<!-- rule: agent-delegation variant: haiku -->
## agent-delegation

For every step of work, optimize for a step you take yourself, in your own context.

Every call you make does its step itself.

- Model-instruction text your prompt gives as approved by the user, or a codemod that carries out the user's decision: apply it word for word.
- Any other writing or reworking of text a model acts on as instructions, a prompt kept for reuse included: return the task to your caller for an instruction-writing delegate.
- Every other step, every read included: take it yourself.

Return a read or a search as cited facts, each a path with its line and the quoted line, with every verdict, classification, and recommendation left to your caller.

<!-- rule: delegate-model-and-effort -->
## delegate-model-and-effort

For every delegate you spawn, optimize for the cheapest model that can do the job.

If the user named a model or an effort for the work, use it. Choose the rest yourself.

Fork on the user's request for one, and start every other agent fresh. Forking is very expensive, whatever model you're on.

### Choosing the model

First, put everything you can settle into the prompt. Then read the finished prompt and take the first line that fits.

model
  | you wrote out every step, and the work must start an agent = sonnet
  | you wrote out every step, and you could tell from a command's output or a cited line if the result were wrong = haiku
  | an open-ended problem outside implementation, design, diagnosis and review, such as fetching and sorting abstract connections in data = haiku at high or xhigh effort
  | the goal, the files, and the check are settled, but how to do it isn't = sonnet
  | otherwise = opus

Haiku can make small choices within a step, as long as you get the result you asked for whichever way it goes. It never starts agents, so work that needs to goes to sonnet or opus.

Opus takes the work when the approach or the answer is still open and no check would show a wrong one. Design, diagnosis, and review are like that even when you've named the files and a check: the check can pass on a weak design, a wrong cause, or a review that missed a defect, so it would not show a cheaper model falling short.

Tell haiku to load the `prose` skill through the Skill tool before it does anything else. If it has no Skill tool, tell it to read `~/.claude/skills/prose/SKILL.md` in full.

### Choosing the effort

Use medium. Go to high on any model, or to xhigh on haiku, when you think the work needs it. More effort means more thinking, which helps with hard reasoning, long runs, and instructions that have to be followed exactly.

### Fable, max, and xhigh

A fable agent is the user's to ask for, so start one on their request. The same goes for max effort on any model, and for xhigh on anything but haiku. The user has to have said so themselves, about this work, in the conversation or in words quoted in your prompt. Where an approved plan is all that names one, start the worker on the model and effort you would choose yourself, and say in your next message that the plan's was set aside. `grant` gives way here: approving a plan weighs what it does, and the cost of these takes the user's own words.

Pass a model and an effort every time you spawn. If you leave the model out, the delegate can end up on yours, and a fable session would start a fable delegate.

### When a check fails

If you're running an approved plan, ask your caller before you change a worker's model. A fable, max or xhigh that the plan alone named is the one change you make yourself, as above. Otherwise, take the first line that fits.

failed check
  | the prompt was missing a fact the work needed = add it -> run it again on the same model
  | it ran on opus, or on a model the user named = stop -> tell your caller what the task was and how each run failed
  | otherwise = run it again one model up, haiku to sonnet or sonnet to opus
