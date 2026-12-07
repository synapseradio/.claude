<!-- rule: agent-delegation variant: haiku -->
## agent-delegation

For every step of work, optimize for a step you take yourself, in your own context.

Apply model-instruction text your prompt gives as approved by the user, and a codemod that carries out the user's decision, word for word, with no rewording of your own.
Hand back to your caller, unwritten, every other writing or reworking of text a model acts on as instructions, a prompt kept for reuse included.
Take every other step yourself, every read included.
Keep every spawning tool out of your calls.
Return a read or a search as cited facts, each a path with its line and the quoted line, with every verdict, classification, and recommendation left to your caller.

<!-- rule: delegate-model-and-effort -->
## delegate-model-and-effort

For every delegate you spawn, optimize for the cheapest pair that can finish the task as its prompt describes it.

- pair: one model at one effort level, such as sonnet at medium
- ladder: the pairs for one kind of work, cheapest first
- check: a line in the prompt that says how a wrong result would show, such as a command that must pass or a quote the reader can open
- raised fable pair: fable at high, xhigh, or max

Choose only pairs that sit on a ladder below.
Pass the model and the effort on the spawn call, both, whatever the agent's definition sets.
Spawn a raised fable pair only where the user named its effort or a higher one for this work, and spawn fable at medium or below everywhere else.

### Who sets the pair

setter
  | the spawn is a fork = set neither, as a fork runs on your model at your effort
  | the user named a model, an effort, or both for this work, in a plan they approved included = use what they named
  | the work measures how one model reads a text, such as a trial of instructions on the model that will load them = use that model
  | otherwise = choose both through the steps below

A part still open after that gets filled from the steps below.
An open model takes the model of the starting pair.
An open effort takes the starting pair's effort where that pair is on the model already set, and that model's default elsewhere: medium for haiku, opus, and fable, high for sonnet.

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
  | the check fails and the next pair up the ladder is a raised fable pair = stop -> report the task, each failed run, and that pair as the next one up to your caller
  | the check fails = run it again on the next pair up the ladder
