# Worker prompt

For every prompt you compose for an agent you start, optimize for a prompt that holds the agent's name, where its instructions are, and nothing it can read for itself.

Entered: you are about to start a worker, an integrator, or a researcher of the run.

## The form

Compose the prompt in these parts, in this order, adding no instruction about the work.

1. The `Effort` line: the effort the worker's `status` entry names.
2. The `Hi` line, opening `Hi [the model that entry names].`: a welcome that names the worker's role in this run.
3. Perspective: one sentence, from the worker's `work`.
4. Task: the lines below, with each bracket filled.

   ```text
   Your name in this run is [name]. runbook stands for [the command prefix in full], and the run book is [rb]. Read [the absolute path of this directory]/worker.md and follow it.
   ```

   For a researcher, the last sentence names `researcher.md` in place of `worker.md`. Where the entry names haiku, read `choosing-models.md` in the directory this file is in, and open the Task with the `prose` line its "Choosing the model" section gives for haiku.
5. Context: the plan's `goal`, and the absolute path of the directory the worker works in: its workspace where a wave's `create` step made one, and the repository's root otherwise.
6. Target Outcomes, as this line.

   ```text
   Your report opens as your instructions say.
   ```

## Through every prompt

- Hand over nothing of the worker's material; the worker reads it for itself.
- Pass the model and the effort the worker's `status` entry names on the spawn call, both.
- Keep words about thinking harder or being thorough out of every prompt, since effort is the one control for how much a worker thinks.

## A replacement

Give a replacement for a worker that failed or reported `blocked:` the same prompt, then each answer given to its predecessor's questions. It works in the same workspace.

Ends: the prompt holds the six parts. Next: the step of your own instructions that starts the agent.
