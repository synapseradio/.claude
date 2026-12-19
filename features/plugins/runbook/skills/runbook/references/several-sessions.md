# Several sessions

This file applies where the plan takes a handoff from one session to the next. A plan takes a handoff only where one or more steps wait on something outside the session: a review, a deploy, a job still running when the session ends, or a person's answer that arrives later. Count these from the request at the size pass.

Plan each boundary between sessions so the next session starts holding only the plan and a note, and loses nothing.

## Gather

- Place each boundary at a wave's end, with everything landed. A handoff in the middle of a unit hands over half-held state nobody wrote down.
- For each boundary, name what the next session waits on and the command or page that shows it arrived.
- Hold an outside gate, such as a deploy or a release, as holding back only shipping: the push, the pull request, or the deploy of the work that depends on it. Every unit, on either side of a fixed contract, builds and lands on its local branch in the same wave, before the handoff. Only the shipping step, or a step that uses the deployed thing, sits after the handoff, and the gate stands in the plan as that step's condition, apart from every unit's waits.
- Find where a handoff note lives here. Where the instructions your session holds name a place and a form for one, use theirs. Otherwise the note goes under `artifacts/` in the run book, written with `runbook put --runbook [the run book] --file artifacts/[the note's name] --output` and read with `runbook read --runbook [the run book] --file artifacts/[the note's name]`.

## Write

- Split Work into one part per session, each ending in a handoff step that holds the handoff note template for the executor to fill.
- Write each part so its session needs only the plan file and the note before it. The note carries what the session learned and what the plan could not know.
- Open each later part with a step that reads the note, confirms with a command that each commit the note lists as landed sits on the branch the note names, and confirms the awaited event with its command.

## Verify

Back to write where one fails:

- Every session part starts from a state the plan describes, and ends with every commit landed and a note written.
- Each part draws only on the plan file and the note before it.
- Each outside gate conditions one shipping step, every unit lands before the handoff that gate causes, and no unit's wait, check, or landing names the gate.
