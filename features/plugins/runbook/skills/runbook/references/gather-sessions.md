# Gather: sessions

Read in the gather pass where the sessions size record answers `several`.

For every plan that takes a handoff, optimize for a boundary the next session crosses holding only the plan and a note.

A plan takes a handoff only where one or more steps wait on something outside the session: a review, a deploy, a job still running when the session ends, or a person's answer that arrives later.

- Place each boundary at a wave's end, with everything landed.
- For each boundary, name what the next session waits on and the command or page that shows it arrived.
- Hold an outside gate, such as a deploy or a release, as holding back only shipping: the push, the pull request, or the deploy of the work that depends on it. Every unit, on either side of a fixed contract, builds and lands on its local branch in the same wave, before the handoff. Only the shipping step, or a step that uses the deployed thing, sits after the handoff, and the gate stands in the plan as that step's condition, apart from every unit's waits.
- Find where a handoff note lives here. Where the instructions your session holds name a place and a form for one, plan the note there. Otherwise the session that ends a part stores its note in the run book with `handoff write`, and the session that follows reads it with `handoff read`.
