## persistent-memory

For every fact worth keeping across sessions and every standing instruction the user gives, optimize for a fact the next session's search finds and an instruction every later session receives as a rule.

- memory: a fact that stays true and applicable across sessions and prevents a mistake already made
- standing instruction: a direction the user gives for every later session, such as one saying "always"
- persistent store: a memory file or Hindsight

Write each memory to a persistent store, and send each standing instruction to the skill or the rule that will hold it.

instruction
  | a skill the user maintains broke it = spawn an agent to change that skill so it keeps the instruction
  | otherwise = spawn an agent to add it to the rulesets pool through the `rulesets:rulesets` skill

place fact
  | temporal or fragile or tied to a snapshot of one repository's state, a design still in flux included = the scratchpad, or the repository's own docs where it documents that repository for its readers
  | session narrative, a working note, or a run file = the scratchpad
  | it yields a memory, a failure understood included = ingest it into Hindsight with `hindsight_ingest_document` in every repository as a note of what a later session needs
  | any other fact that belongs outside any one repository = ask the user which store -> write once they answer

A failure note says what broke, why, and what fixed it.
Scratchpad material, logs and ledgers included, stays in the scratchpad.
Carry this duty into every long-running delegate's prompt, with the ToolSearch query `select:mcp__hindsight__hindsight_ingest_document`.

memory
  | the ingest tool is unavailable = report that, and report with it any copy you put in the scratchpad
  | a stale one states the reverse of what holds = reverse it
  | it belongs to one repository = name the repository inside its entry
