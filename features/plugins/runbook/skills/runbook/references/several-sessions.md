# Several sessions

Read this when the size pass answers a handoff: the work outgrows one context, or waits on something outside the session. A session ends where its context fills, or where a step must wait on a review, a deploy, a long job, or a person's answer. Plan the boundary so the next session starts cold and loses nothing.

## Gather

- Place each boundary at a wave's end, with everything landed. A handoff in the middle of a unit hands over half-held state nobody wrote down.
- For each boundary, name what the next session waits on and the command or page that shows it arrived.
- Hold an outside gate, such as a deploy or a release, as holding back only shipping: the push, the pull request, or the deploy of the work that depends on it. Every unit, on either side of a fixed contract, builds and lands on its local branch in the same wave, before the handoff. Only the shipping step, or a step that uses the deployed thing, sits after the handoff, and the gate stands in the plan as that step's condition, apart from every unit's waits.
- Find where a handoff note lives here. Where the session's rules or a skill define a place and a form for one, use theirs. Otherwise the note goes under `artifacts/` in the run book.

## Write

- Split Work into one part per session, each ending in a handoff step that holds the handoff note template for the executor to fill.
- Write each part so its session needs only the plan file and the note before it. The note carries what the session learned and what the plan could not know.
- Open each later part with a step that reads the note and confirms the awaited event with its command.

## Verify

Back to write where one fails:

- Every session part starts from a state the plan describes, and ends with every commit landed and a note written.
- Each part draws only on the plan file and the note before it.
- Each outside gate conditions one shipping step, every unit lands before the handoff that gate causes, and no unit's wait, check, or landing names the gate.
