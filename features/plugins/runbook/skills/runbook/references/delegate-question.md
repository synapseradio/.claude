# Delegate a question

For every read, check, measurement, or piece of research a pass needs, optimize for an answer that arrives with the source it rests on.

Entered: a pass needs a read, a check, a measurement, or research.

Take the first arm that fits.

```text
question
  | your tool list holds no spawning tool, or the whole of it fits one
    tool call
      = do it yourself -> step 4
  | it names two or more repositories
      = one delegate per repository, by steps 1 to 4
  | otherwise
      = one delegate, by steps 1 to 4
```

## Steps

1. State the question, what counts as an answer, the sources to start from, and the form of the return: findings, each with its path and line, its URL, or the command that showed it; or an explanation with its sources.
2. Start the delegate on the smallest model your spawning tool offers wherever every step it takes is written in its prompt, and otherwise on the model you run on. Start the delegates of every question open at the same moment in one message, and run in the background each one the pass can go on without. A delegate is no worker: store nothing for it with `worker set`.
3. Where a delegate runs in the background, store the wait with `wait set`, as a wait on a delegate. Once none is out, run `wait clear`.
4. On each return, add each cited finding as a known record with its citation, and each finding that arrives without one as a must-verify record, with `record add`.
5. Store a finding or a design a later reader needs whole with `document put`, or with `context put` where one unit's work alone needs it.

Ends: each question has its known records or a must-verify record.

Next: the step that sent you here.
