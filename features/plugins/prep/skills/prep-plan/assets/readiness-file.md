# Readiness file

The plan's items, one line each, kept at `artifacts/readiness.md` in the run book. Write every line in one of these forms, replacing each bracket with what it describes. Keep the `- unit:` and `- contract:` prefixes and their field keys exactly, since `plan-waves.py` reads them.

```markdown
- pass: [the pass in progress] | [what it waits on]
- intent: [the problem the work solves and what the user expects of the result, in the user's words where they carry weight] | [open, or confirmed with the words that confirmed it]
- story: As a [person and their role], [in the situation where the need arises], I want [what they do or see], so that [what it lets them do next]. | done when: [an end state someone can observe]
- size: [one per size question: its answer and the fact that decided it]
- tool: [a tool found for a job the plan has, with the evidence; or the job and "nothing found"]
- decision: [a choice the plan carries; source said, shown, or inferred; confirmed or open]
- known: [what a source shows, with the source and date read]
- assumed: [what lacks a source, with the evidence to seek; verified before the user sees it]
- must verify: [a claim the plan rests on, with the check that settles it]
- must determine: [a question of approach, a tradeoff, or a fact, that only the user settles]
- contract: [name] | [fixed or open] | [the boundary it sits on, and its statement or where the plan states it]
- unit: [name] | [what it changes] | owns: [paths, each with #region where another unit changes the same path] | provides: [contracts] | consumes: [contracts] | waits: [units, each with the code it needs, or none]
- file: [a run-book file's name] | reader: [the one agent or lane it is written for]
- side: [a request sorted as a side lane] | branch: [its branch] | [running, or landed with its SHA and subject]
- subplan: [name] | goal: [its Goal line] | owner: [the agent that runs it] | contracts: [each contract at its edge, by name] | run book: [its absolute path, or "out" until its planner returns]
```

The file holds exactly one pass line, its first line. It names one of align, size, gather, settle, ask, write, verify, and exit, and what that pass waits on: an answer, a delegate's return, or nothing. Rewrite it at each change of pass and each change in what the pass waits on. Planning that was interrupted resumes at the pass this line names.

A story's subject is a person who is inconvenienced, blocked, or dissatisfied with how things stand.

A tool the session's rules or the repository's docs name for a job outranks a detected one for that job.

A line a source settles becomes a known line, with its source and the date read, and stays settled until evidence contradicts it. An assumed line becomes a must verify line once its check is named. A change that meets no boundary gets one known line saying so, with what was read to know it.
