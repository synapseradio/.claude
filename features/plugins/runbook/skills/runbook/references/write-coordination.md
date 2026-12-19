# Write: coordination

Read in the write pass where `status` gives `worked_by` as `coordinator`, at the step that sets the plan's coordination fields.

Uses the terms of `gather-workers.md`; read it where you do not hold it.

For every coordination field you set, optimize for steps a coordinator carries out with no judgment call left in them.

The coordination fields are `coordinator_agent_type`, `waves`, `messages`, `conventions`, `escalation_kinds`, and `finish`.

## Every step

- Give every step one actor and one end someone can observe.
- Give exact commands and exact names. `Set up the workers` becomes one command per worker, naming what it starts from.
- Settle sizes, splits, and orders now. A step that begins `decide whether` belongs in planning.
- Keep implementing, edits inside a worker's files, and the content of every worker's material out of the coordinator's steps. It waits for reports in place of polling.
- Put everything the coordinator would only pass along in a stored worker or a unit record.
- Give each unit record one sentence, as its `makes_true`, that tells the coordinator what the unit makes true.

## `coordinator_agent_type`

Take it from the tool record the gather pass added for the coordinator agent.

## `waves`

Give one entry per wave of the order `waves` stored, written as the coordinator's steps.

- `before`: the code the wave's units wait on, landed on the trunk, as a command that shows it exists.
- `create`: what to create for the wave, each as its exact command.
- `ends_when`: every worker of the wave reported landed and each landing stands recorded, with a check between waves only where the user asked for one.

Start a researcher in the wave before the one whose unit builds on its answer.

## `messages`

Give one row per event that changes what another agent does. Every plan with workers carries at least the rows below. Add a row for each kind of report this plan's workers send that the rows leave out, a failed check for one.

| event | from | to | holds |
| --- | --- | --- | --- |
| a unit lands | its worker | coordinator | the commit's SHA and subject, the base SHA its change starts from, each contract it implemented exactly as stated, and a branch and a rebase outcome where the setup gives them; the coordinator records it with `unit land` |
| a unit a worker waits on lands | coordinator | the waiting worker | the SHA, and the order to bring its work up to the trunk or to start |
| a worker finds a contract wrong | that worker | coordinator | the contract's name, the conflict, the change it proposes; that part of its work stops |
| a contract must change | coordinator | whoever started the coordinator | the contract's name, the conflict, and the proposed change, since the change waits for a reopen and a new approval |
| a worker is blocked | that worker | coordinator | one question, with the options it would choose among |
| a researcher finishes | the researcher | coordinator | the answer in one line, and the unit that consumes it |
| a worker's question is a judgment call | coordinator | whoever started the coordinator | the question as the worker put it, the worker it came from with the unit it works, and which workers wait on it |
| the answer arrives | whoever started the coordinator | coordinator | the answer; the coordinator passes it on word for word |

## `conventions`

State once anything two or more agents each state or rely on, such as a naming scheme, an id format, or a commit message form, one rule per entry.

## `escalation_kinds`

Name each kind of question this plan sends up to the advisor beyond a contract found wrong, so the coordinator is left no judgment call.

## `finish`

State the work that needs every landing, whether a skill that simplifies landed code runs, and each suite run once on the trunk after every unit lands.
