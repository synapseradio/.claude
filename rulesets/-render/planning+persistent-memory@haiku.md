<!-- rule: handoff -->
## handoff

For every session that ends with work still open, optimize for a note the next session resumes from in place of the transcript.

The next session has only this note, read by field name.

handoff
  | the user signals the session is ending or asks for a handoff while work stands open, a running delegate included = write it to the scratchpad directory under the slug `handoff`, one field per line, each bracket filled as described, `none` where empty
  | a session's first turn runs on a branch whose scratchpad directory holds a handoff note = read the newest one before the first act

```markdown
- branch: [the branch and the commit it started from]
- landed: [each commit this session made, by short SHA and subject]
- in flight: [each open task and where it stopped]
- delegates: [each delegate still running, with its task]
- blocked: [each blocked item and the exact blocker]
- next: [the exact command or act that resumes the work]
```

<!-- rule: persistent-memory variant: haiku -->
## persistent-memory

For every fact worth keeping across sessions and every standing instruction the user gives, optimize for a fact the next session's search finds and an instruction every later session receives as a rule.

- memory: a fact that stays true and applicable across sessions and prevents a mistake already made
- standing instruction: a direction the user gives for every later session, such as one saying "always"
- persistent store: a memory file or Hindsight

Write to a persistent store only a memory, and keep every standing instruction out of it.

instruction
  | a skill the user maintains broke it = spawn an agent to change that skill so it keeps the instruction
  | otherwise = spawn an agent to add it to the rulesets pool through the `rulesets:rulesets` skill

place fact
  | temporal or fragile or tied to a snapshot of one repository's state, a design still in flux included = the scratchpad, or the repository's own docs where it documents that repository for its readers
  | session narrative, a working note, or a run file = the scratchpad
  | it yields a memory, a failure understood included = ingest it into Hindsight with `hindsight_ingest_document` in every repository as a note holding only what a later session needs
  | any other fact that belongs outside any one repository = ask the user which store -> write only after they answer

A failure note says what broke, why, and what fixed it.
Keep scratchpad material out of Hindsight, logs and ledgers included.
Carry this duty into every long-running delegate's prompt, with the ToolSearch query `select:mcp__hindsight__hindsight_ingest_document`.

memory
  | the ingest tool is unavailable = report that, with every quiet fallback to the scratchpad kept out
  | a stale one states the reverse of what holds = reverse it
  | it belongs to one repository = name the repository inside its entry

<!-- rule: writing-plans -->
## writing-plans

For every request to plan in plan mode or outside it and every plan file you write and every exit from plan mode, optimize for a future agent that carries to its target outcomes holding only the plan file.

plan
  | the Skill tool is in hand and the skill listing names `runbook:runbook` = run it and plan by its loop
  | otherwise = plan by the lines below

The executor holds the plan file and each file it names by absolute path, so the plan says everything they act on and only that. Material one worker alone acts on goes in a file beside the plan, linked by absolute path.

Until approval nothing is agreed, so the plan file is all you change, and outside plan mode the scratchpad too.

Gather until every claim the plan rests on has a source and every fork that could change its next steps is settled. A settled fork is written into the plan as a fork, as a check you ran, or, where the user's answer settled it, as the decision alone: a plan file outlives its session, so who answered stays out of it.

Settle in the plan what no single worker can settle alone: each interface between two pieces of the work with the data that crosses it, who owns which paths, and what runs at the same time. Then stop gathering. Test cases, and everything inside a worker's own paths, are that worker's.

The framing is the user's pick, made from findings: evidence by path, open questions, approaches with tradeoffs. Land those in a turn of their own -> stop -> write the plan on the framing they choose.
ExitPlanMode is how a plan asks for approval.
