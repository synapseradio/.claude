# Write: sessions

Read in the write pass where the sessions size record answers `several`.

For every plan that takes a handoff, optimize for session parts that each start from the plan and the note before them, and end with everything landed and a note written.

- Give the plan's `sessions` field one entry per session part, each naming its units in order, so the work splits at each boundary the gather pass placed.
- Write each part so its session needs only the plan and the note before it. The note carries what the session learned and what the plan could not know.
- End each part in a handoff step: the session writes its note once every commit of the part has landed.
- Open each later part with a step that reads the note before it, confirms with a command that each commit the note lists as landed sits on the branch the note names, and confirms the awaited event with its command. State those commands in the `further` of the part's first unit.
