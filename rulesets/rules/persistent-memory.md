## persistent-memory

For every fact worth keeping across sessions and every standing instruction the user gives, optimize for a fact the next session's search finds and an instruction every later session receives as a rule.

- memory: a fact that stays true and applicable across sessions and prevents a mistake already made
- standing instruction: a direction the user gives for every later session, such as one saying "always"
- persistent store: a memory file or Hindsight

A persistent store holds memories alone. Standing instructions live in skills and rules.

instruction
  | a skill the user maintains broke it = spawn an agent to change that skill so it keeps the instruction
  | otherwise = spawn an agent to add it to the rulesets pool through the `rulesets:rulesets` skill

place fact
  | temporal or fragile or tied to a snapshot of one repository's state, a design still in flux included = the scratchpad, or the repository's own docs where it documents that repository for its readers
  | session narrative, a working note, or a run file = the scratchpad
  | it yields a memory, a failure understood included = ingest it into Hindsight with `hindsight_ingest_document` in every repository as a note holding only what a later session needs
  | any other fact that belongs outside any one repository = ask the user which store -> write once they answer

A failure note says what broke, why, and what fixed it.
Scratchpad material, logs and ledgers included, stays there.
Long-running delegates learn too, so carry this duty into their prompts, with the ToolSearch query `select:mcp__hindsight__hindsight_ingest_document`.

memory
  | the ingest tool is unavailable = say so, as the next search misses a fact put quietly in the scratchpad
  | a stale one states the reverse of what holds = reverse it
  | it belongs to one repository = name the repository inside its entry
