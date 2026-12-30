# The runbook skill's prompt set, designed

This document fixes which instruction files the runbook skill has, what each holds, who reads each, and what delivers it. A writer holding one file's outline here and that command's entry in the command-line design can write the file.

The command-line design is `features/plugins/runbook/docs/design/command-line.md`, cited below as "CLI" with a section number. It is the home of every command's name, fields, response, and refusal reasons, and of the run book's layout. This document repeats those names and adds what an agent puts in each field. Every command name, field name, allowed value, reason name, and path below was checked against that file's design for the layout by unit: one run book per plan, units that hold units, and no nested run book. Section 7 lists what this document settled and where the two documents leave a gap.

Sources for what the files must say: the decision records in `~/.claude/plugins/data/runbook-claude-root/runbooks/-claude/runbook-restructure.runbook/artifacts/readiness.md` (cited as decision-N), the restructure plan `~/.scratchpad/-claude/runbook-improvements/runbook-restructure-plan__10-52AM_19-12-2026.md` (cited as "plan"), the specification `~/.scratchpad/-claude/runbook-improvements/runbook-formal-specification__11-46AM_19-12-2026.md` (cited as "spec" with a gap or section id), and today's instruction files under `~/.claude/features/plugins/runbook/`.

A clause ending `[?]` states something I reasoned to and no run has shown. A clause ending `[.?]` states something relayed to me without a source I could open.

## Contents

0. Rules every file follows
1. The list of prompts
2. Outlines
3. The entry file
4. Map from today's files
5. Three files drafted in full
6. For the user
7. Choices settled here, and where this document and the command-line design differ

## 0. Rules every file follows

### 0.1 Data in, and what that does to the prompts

The script stores a run book as JSON and renders `plan.md`, each unit's file, each researcher's question file, and each handoff note from it (CLI 1.5). An agent supplies fields and reads fields. No agent fills a Markdown template, and no command returns rendered Markdown. An agent opens a rendered file in two places alone, and in both the file is `plan.md`: the session that works a plan itself works from it, and `publish` has the main agent copy it into the plan-mode file where the harness refuses the script's own write.

Three things follow for this design.

- What belongs in a field is stated once, as the bracketed text of that field in the JSON template of the command that writes it: `record-add` for a record's fields, `plan-set` for the plan's, `worker-set` for a worker's, `handoff-write` for a handoff note's.
- The fixed sentences that today's templates carry as instructions to an executor move into references the executor reads: `worker` and `researcher` for a plan's workers, `worker-prompt` and the agent file for the coordinator, `work-session` for a session that works a plan itself.
- The files under `skills/runbook/assets/` become the script's render layouts. They hold headings and labels, and one instruction: the plan's Run line, which sends a reader holding only the rendered plan to the `hand-over` reference by its absolute path.

The run book's layout, as CLI 1.6 draws it. The script derives every path in it from a name, and no agent gives a path inside a run book.

| path in the run book | holds | first written by |
| --- | --- | --- |
| `state.json`, `.state.lock` | the stored JSON, and the lock a write holds | `open` |
| `plan.md` | rendered: the plan | `open` |
| `plan-documents/readiness.md` | rendered: the records | `open` |
| `plan-documents/[name]` | free: text planning produces and keeps about the plan as a whole, the alignment included | `document put` |
| `units/[unit]/unit.md` | rendered: the unit, with the fields of the worker that holds it | `record add` of kind `unit` |
| `units/[unit]/notes.md` | rendered: the unit's notes | `unit note` |
| `units/[unit]/context/[name]` | free: a file that bears on the unit's work, prepared by a planner or produced by the unit's work for another unit to read | `context put` |
| `units/[unit]/logs/[name]` | free: raw output of work on the unit | `log put` with `unit` |
| `units/[unit]/units/[unit]/` | a unit this unit holds, in the same layout, to any depth | `record add` of kind `unit` with `parent` |
| `questions/[researcher]/question.md` | rendered: a researcher's question | `worker set` with role `researcher` |
| `questions/[researcher]/answer.md` | free: that researcher's answer | `answer put` |
| `handoffs/[session].md` | rendered: one session part's handoff note | `handoff write` |
| `logs/coordinator-log.md` | rendered: the run's events | `open` |
| `logs/[name]` | free: raw output that belongs to no one unit | `log put` without `unit` |

A worker is an agent that carries out units of the approved plan or answers a question for the run. A worker of role `worker` or `integrator` is an assignment stored against units and has no directory: what it writes sits with the unit it works. A researcher has the directory of its question. A delegate the planner starts during planning is no worker: it is stored nowhere, and what it produces that is worth keeping goes in as a planning document, or as a context file of the unit it bears on. A session that works a plan itself is stored as no worker either, and writes to its unit as a worker would.

### 0.2 Four kinds of file, and how one reaches an agent

No command prints a prompt. An agent opens each reference with its own file-reading tool. The entry file gives the references directory once, as `[refs]`. Every reference names the next file by its path inside that directory, as `gather-units.md` or `refused/gate_unmet.md`. An agent that has not loaded the skill, such as a coordinator, a worker, or a delegate, gets the directory's absolute path in its prompt.

| kind | place | holds | reaches its reader |
| --- | --- | --- | --- |
| entry | `skills/runbook/SKILL.md` | what a planner holds through every pass | by the Skill tool, at load |
| command reference | `skills/runbook/references/[command words joined by hyphens].md` | what one command is for, its call with the JSON template, how to fill it, what to do with its response, and one line per refusal reason | read before the reader's first call of the command |
| handling reference | `skills/runbook/references/refused/[reason].md` | what the agent does when a call is refused for that one reason | read only when that reason arrives, from the path the command's reference gives for it |
| step reference | `skills/runbook/references/[name].md` | the steps of one pass, the rules one pass adds under one condition, one procedure several passes call, or the standing instructions of one role in a run | read at the step, or from the prompt, that names its path |

The coordinator's agent file, `agents/work-coordinator.md`, is a fifth file of its own kind: the harness delivers it as the system prompt of the coordinator agent.

### 0.3 Where an instruction goes

Place each instruction by the first arm that fits. An instruction stands in the one file its arm names.

```text
place instruction
  | the script computes it, enforces it, or renders it: a gate, a derived
    value, a required field, a fixed word of a rendered file
      = no file states it; the step that needs it names the command alone
  | it says what an agent does when a call is refused for one reason
      = that reason's handling reference
  | it says what one command is for, what belongs in a field of its JSON,
    or what to do with a field of its response
      = that command's reference
  | it holds for a planner through every pass
      = the entry file
  | it orders the steps of one pass, or chooses the pass that follows
      = that pass's step reference
  | it applies in one pass, only where a condition on the records holds
      = that pass's add-on reference for the condition
  | two or more passes call it as a procedure
      = a moment reference
  | it tells a worker, a researcher, or a session working a plan what to do
    with the data it reads
      = that role's reference
  | it is the coordinator's stance or procedure
      = the agent file
```

Three consequences bind every writer.

- A step reference names a command by its name alone, as `record add`. It holds no flag, no field's content rule, no JSON, and no word about a refusal. It may name a field where a step routes on its value.
- A command reference holds no sentence about when in a pass the call is made. The step that calls it says so.
- A command reference's Refused part holds one line per reason, each giving the handling file's path, and no word of what to do.

### 0.4 The form of each kind

Every file is written as model instructions: one opening sentence naming scope and aim, a terms list where the file coins a term, short sections on one concern each, cases mapped to acts in guard blocks, every directive written as the act to take, and no argument for a rule (plan, Decisions, "File form").

A command reference has these parts, in this order, and no other:

```markdown
# `[command]`

[one sentence: "For every `[command]` call, optimize for [what a good call leaves in the run book]."]

## Call

[one fenced bash block: the call with its JSON template, each value a bracketed point]

## Fill

[one line per rule no single bracket can hold; left out where every bracket says enough]

## Response

[one line per response field the agent acts on, as the act; left out where it acts on none]

## Refused

[the line "Each file below is in the directory this file is in.", then one line per reason beyond the shared ones: `reason` -> read `refused/reason.md`]
```

A handling reference is one heading and at most one guard block:

```markdown
# `[reason]`

[one sentence naming what the response's fields identify, as the agent reads them]

[the act, or a guard block keyed on which command was refused or on a field of the response]
```

A pass reference has: the opener, `Entered:`, terms it alone uses, `## Steps` numbered, each naming at most one command, rules that hold through the pass, and `## Next` as one guard block whose every arm ends in a `pass move` target or a named procedure.

An add-on reference opens on the condition under which its pass reads it, then holds bulleted rules or one guard block per sorting decision. A `write-` or `verify-` add-on that uses its topic's terms opens with the line "Uses the terms of `gather-[topic].md`; read it where you do not hold it."

A moment reference has: the opener, `Entered:`, the guard that picks a path, numbered steps, `Ends:`, `Next:` (plan, Decisions, "Loops").

A role reference has: the opener, the calls its reader runs, already written out with one bracket for the reader's name, and the reader's work as short sections keyed on the fields its read returns.

### 0.5 Words fixed across files

- record: one stored item about the plan. No file says "line" for it (decision-25).
- `runbook`: stands for the command prefix. The entry file and a started agent's prompt each give the prefix to their reader.
- `[rb]`: the run book's absolute path.
- `[refs]`: the references directory's absolute path.
- fetch: read `[refs]/[name].md` whole with your file-reading tool before the next act. In this document "fetch `gather-units`" stands for that; the final files write the path, as "read `gather-units.md`".
- whoever started you: the user for the session's main agent, otherwise the agent whose prompt the reader runs under.
- No file says "resume" of an agent. An agent that stops is followed by a fresh agent that reads what the stopped one stored (decision-6, decision-13). No file has an agent message another agent after that agent's final report, since such a message resumes it.

### 0.6 One line that crosses three files

The first line of a final report is read by a different agent than the one that writes it. Each of the three states it for its own reader, in the same words: `landed <SHA> <subject>` or `blocked: <question>`, then `base <SHA>`.

| file | reader | states |
| --- | --- | --- |
| `references/worker.md` | the worker | what to open its report with |
| `agents/work-coordinator.md`, Reports | the coordinator | what every final report opens with |
| `references/delegate-mission.md` | the planner | what a mission's report opens with |

A change to the report line changes these three files together. It is the one cross-file contract in the set. A worker's report adds one `unit <name> <SHA>` line for each unit it worked, after the base line; `worker.md` and the agent file state that line, and a mission's report has none.

## 1. The list of prompts

Readers: P is a planner, either the session's main agent or a planner another agent started. M is the main agent alone. D is a delegate a planner starts to cut one unit into units. C is the coordinator. A is the advisor, which is the main agent after approval. W is a worker or a researcher. X is a session that works a one-unit plan itself.

Every file below but the first two is `skills/runbook/references/[name].md`, and its reader opens it with its own file-reading tool. "Named by" says which file or prompt gives its reader the path. This list replaces the restructure plan's Target layout.

### 1.1 Entry and agent file

| file | serves | read by | delivered by |
| --- | --- | --- | --- |
| `skills/runbook/SKILL.md` | the moment the skill loads | P | the Skill tool |
| `agents/work-coordinator.md` | the whole run of an approved plan | C | the harness, as the agent's system prompt |

### 1.2 Command references

One per command of CLI section 2. Named by `calls`, whose rule gives the path for any command.

| name | command | read by |
| --- | --- | --- |
| `open` | `open` | P |
| `status` | `status` | P, C, A, X |
| `pass-move` | `pass move` | P |
| `wait-set` | `wait set` | P |
| `wait-clear` | `wait clear` | P |
| `reopen` | `reopen` | M |
| `validate` | `validate` | P |
| `publish` | `publish` | M |
| `approve` | `approve` | M |
| `record-add` | `record add` | P, D |
| `record-set` | `record set` | P |
| `record-drop` | `record drop` | P |
| `record-list` | `record list` | P, D, C, A, X |
| `tools` | `tools` | P |
| `waves` | `waves` | P |
| `plan-set` | `plan set` | P |
| `plan-read` | `plan read` | P, C, A, X |
| `worker-set` | `worker set` | P |
| `worker-drop` | `worker drop` | P |
| `worker-read` | `worker read` | P, A |
| `unit-read` | `unit read` | P, A, X |
| `unit-note` | `unit note` | A, X |
| `document-put` | `document put` | P |
| `document-read` | `document read` | P, C, A, X, W |
| `context-put` | `context put` | P, W, X |
| `context-read` | `context read` | P, C, A, W, X |
| `answer-put` | `answer put` | W |
| `answer-read` | `answer read` | P, C, A, W |
| `log-put` | `log put` | C, X, W |
| `handoff-write` | `handoff write` | X, C |
| `handoff-read` | `handoff read` | M, X |
| `run-start` | `run start` | C, X |
| `run-check` | `run check` | C, X |
| `wave-end` | `wave end` | C, X |
| `run-finish` | `run finish` | C, X |
| `run-stop` | `run stop` | C, A, X |
| `worker-spawn` | `worker spawn` | C |
| `worker-report` | `worker report` | C |
| `unit-land` | `unit land` | C, X |

A worker's three standing calls, `worker read`, `unit read`, and `unit note`, stand written out in its role reference (section 5.3), and a researcher's `worker read` in its own. That is the one place a call's template is copied: a change to the fields of one of those commands changes `worker.md` and `researcher.md` with its reference. For `context put`, `context read`, `answer put`, `answer read`, `document read`, and `log put`, the role reference names the command's reference by path, and its reader opens that file only when the work needs the call.

### 1.3 Handling references

Each is `references/refused/[name].md`, read when a response carries that reason. Named by the Refused part of each command reference that returns it, and for every reason by the rule in `calls`. One file per reason, named for the reason and shared by every command that returns it, so a reader finds the file from the `reason` a response carries. The reasons are CLI sections 1.3, 1.4, and 3.

| name | reasons it covers | returned by | read by |
| --- | --- | --- | --- |
| `command_unknown` | itself | any command | any caller |
| `argument_missing` | itself | any command | any caller |
| `input_missing` | itself | any command that carries data | any caller |
| `input_not_json` | itself | any command that carries data | any caller |
| `input_not_object` | itself | any command that carries data | any caller |
| `field_missing` | itself | any command that carries data | any caller |
| `field_unknown` | itself | any command that carries data | any caller |
| `field_invalid` | itself | any command that carries data | any caller |
| `runbook_missing` | itself | any command | any caller |
| `state_missing` | itself | any command | any caller |
| `path_unreadable` | itself | any command | any caller |
| `path_unwritable` | itself | any command | any caller |
| `lock_busy` | itself | any command | any caller |
| `stage_closed` | itself | every write of CLI 1.4, `pass move` | P, C, X |
| `not_planning` | itself | `wait set`, `wait clear` | P |
| `not_at_exit` | itself | `publish` | M |
| `validation_problems` | itself, with every `code` of CLI 3.8 | `validate`, `publish` | P |
| `move_not_legal` | itself | `pass move` | P |
| `gate_unmet` | itself, with the eleven names `unmet` can hold | `pass move` | P |
| `record_missing` | itself | `wait set`, `record add`, `record set`, `record drop`, `worker set`, `run check`, and each command that names a unit: `unit read`, `unit note`, `unit land`, `context put`, `context read`, `log put` | P, D, C, A, W, X |
| `unit_has_units` | itself | `record drop`, `unit land` | P, C, X |
| `unit_has_files` | itself | `record drop` | P |
| `parent_cycle` | itself | `record set` | P |
| `not_closed` | itself | `reopen` | M |
| `run_live` | itself | `reopen` | M |
| `open_records` | itself | `publish`, `approve` | M |
| `not_published` | itself | `approve` | M |
| `plan_changed` | itself | `approve` | M |
| `plan_mode_file_changed` | itself | `approve` | M |
| `no_unit` | itself | `approve`, `waves` | P |
| `id_taken` | itself | `record add` | P, D |
| `size_exists` | itself | `record add` | P |
| `status_move_made` | itself | `record set` | P |
| `waves_problems` | itself, with every `code` of CLI 3.15 | `waves` | P |
| `worker_missing` | itself | `worker drop`, `worker read`, `worker spawn`, `answer put`, `answer read` | P, C, A, W |
| `worker_has_files` | itself | `worker drop`, `worker set` | P |
| `document_missing` | itself | `document read` | P, C, A, X, W |
| `context_missing` | itself | `context read` | P, C, A, W, X |
| `answer_missing` | itself | `answer read` | P, C, A, W |
| `body_missing` | itself | `document put`, `context put`, `answer put` | P, W, X |
| `session_missing` | itself | `handoff write`, `handoff read` | X, C, M |
| `handoff_missing` | itself | `handoff read` | X, M |
| `run_not_startable` | itself | `run start` | C, X |
| `run_not_live` | itself | `run check`, `worker report`, `unit land` | C, X |
| `run_not_running` | itself | `wave end`, `worker spawn` | C, X |
| `wave_mismatch` | itself | `wave end` | C, X |
| `units_not_landed` | itself | `wave end` | C, X |
| `run_not_finishing` | itself | `run finish` | C, X |
| `stories_unchecked` | itself | `run finish` | C, X |
| `run_not_stoppable` | itself | `run stop` | C, A, X |
| `worker_active` | itself | `worker spawn` | C |
| `attempts_spent` | itself | `worker spawn` | C |
| `paths_overlap` | itself | `worker spawn` | C |
| `worker_not_reporting` | itself | `worker report` | C |
| `already_landed` | itself | `unit land` | C, X |
| `no_repository` | itself | `unit land` | C, X |
| `no_trunk` | itself | `unit land` | C, X |
| `commit_unknown` | itself | `unit land` | C, X |
| `not_on_trunk` | itself | `unit land` | C, X |
| `base_not_ancestor` | itself | `unit land` | C, X |

### 1.4 Pass references

Read by P when planning enters the pass. Named by the entry file's passes table, and by each pass's Next guard through `pass-move`.

| name | serves |
| --- | --- |
| `align` | entering the align pass |
| `size` | entering the size pass |
| `gather` | entering the gather pass |
| `settle` | entering the settle pass |
| `ask` | entering the ask pass |
| `write` | entering the write pass |
| `verify` | entering the verify pass |
| `exit` | entering the exit pass |

### 1.5 Add-on references

Read by P at the step of its pass that tests its condition. Named by that pass's reference. `gather-units` is also read by D, named by the prompt `delegate-unit` composes.

| name | serves: its pass, where this holds |
| --- | --- |
| `gather-units` | gather, every plan, at the step that cuts units |
| `gather-tools` | gather, where a tool record has a job other than `asking` |
| `gather-workers` | gather, where `status` gives `worked_by` as `coordinator` |
| `gather-lanes` | gather, where the isolation size record names a mechanism |
| `gather-repositories` | gather, where the repos size record answers `several` |
| `gather-sessions` | gather, where the sessions size record answers `several` |
| `write-plan` | write, every plan, at the step that sets the plan's fields |
| `write-units` | write, where `worked_by` is `coordinator` |
| `write-workers` | write, where `worked_by` is `coordinator`, at the step that stores the workers |
| `write-coordination` | write, where `worked_by` is `coordinator`, at the step that sets the plan's coordination fields |
| `write-lanes` | write, where the isolation size record names a mechanism |
| `write-repositories` | write, where the repos size record answers `several` |
| `write-sessions` | write, where the sessions size record answers `several` |
| `verify-units` | verify, where `worked_by` is `coordinator` |
| `verify-workers` | verify, where `worked_by` is `coordinator` |
| `verify-lanes` | verify, where the isolation size record names a mechanism |
| `verify-repositories` | verify, where the repos size record answers `several` |
| `verify-sessions` | verify, where the sessions size record answers `several` |

### 1.6 Moment references

| name | serves | read by | named by |
| --- | --- | --- | --- |
| `calls` | before an agent's first `runbook` call | P, D, C, A, X | the entry file; the agent file; `work-session`; `hand-over`; the prompt `delegate-unit` composes |
| `story-form` | writing or testing a story record | P | `align`, `verify`, the entry file |
| `asking` | putting a question to the user or to whoever started the planner | P, A | the entry file; each pass that asks |
| `sort-request` | a message mid-planning or after approval that asks for something other than an answer | P, A, X | the entry file; `advise`; `work-session`; `refused/stage_closed` |
| `delegate-question` | a read, a check, a measurement, or research a pass needs | P | the entry file; each pass that delegates |
| `delegate-mission` | side work or pre-foundational work that `sort-request` hands on | P | `sort-request` |
| `delegate-unit` | a unit whose own units a delegate cuts | P | `gather-units` |
| `hand-over` | the plan has just been approved, or a session holds an approved plan and nothing else | M, a fresh session | `approve`; the rendered plan's Run line, by absolute path |
| `advise` | the coordinator is running and sends a question up | A | `hand-over` |
| `choosing-models` | an agent is about to start an agent, or to write a model or an effort into a plan | P, C, A, a worker | `write-workers`; `worker-set`; `gather-workers`; `worker-prompt`; the agent file; `worker`; `delegate-question`; `delegate-mission`; `delegate-unit`; `advise` |
| `worker-prompt` | the coordinator is about to compose the prompt of an agent it starts | C | the agent file |

### 1.7 Role references

| name | serves | read by | named by |
| --- | --- | --- | --- |
| `worker` | the whole work of one worker or integrator in a run | W | its prompt, by absolute path |
| `researcher` | the whole work of one researcher in a run | W | its prompt, by absolute path |
| `work-session` | a session working an approved one-unit plan itself | X | the `hand-over` guard |

The count: 1 entry, 1 agent file, 39 command references, 60 handling references, 8 pass references, 18 add-on references, 10 moment references, 3 role references.

## 2. Outlines

Each outline gives the opener, the terms, the instructions as one line each, and the template where the file serves a command. A JSON template shows each value as a bracketed point; `a | b` inside a bracket lists the allowed values. An optional field carries "leave the field out where" in its bracket. Every field name is the command-line design's.

### 2.1 Command references

Each Refused line reads, in the final file, "`reason` -> read `refused/reason.md`". Below, "each -> its file" stands for one such line per reason.

#### `open`

- Opener: "For every `open` call, optimize for one run book per plan, under a name that says the work."
- Template:

  ```bash
  runbook open <<'JSON'
  {"name": "[a few words that name the work, lowercase, joined by hyphens]",
   "directory": "[an absolute path inside the repository the work changes]",
   "home_template": "[the home template the entry file gives, as it stands there]",
   "plugin_data": "[the plugin data directory the entry file gives]"}
  JSON
  ```

- Fill: copy `home_template` and `plugin_data` from the entry file. A value that still reads `${...}` there was left unfilled; leave that field out.
- Response: `runbook` is `[rb]`; use it in every later call. `created` false says the run book existed: run `status` and carry on at the pass it names.
- Refused: none beyond the shared ones.

#### `status`

- Opener: "For every `status` call, optimize for acting on what the run book stores in place of what you recall."
- Template: `runbook status --runbook [rb]`, no data.
- Response, one line per field a step routes on: `stage` and `pass` say where planning stands; `wait` says what it waits on; `worked_by` says who works the plan, taken as it prints; `form` is `lean` or `brief`; `plan` is the path of the rendered plan; `open.must_verify` and `open.must_determine` list the ids that read open; `published.current` false says the plan changed since it was published; `run.state`, `run.wave`, and `run.workers` say where a run stands, a blocked worker's question included; `units` lists each unit by `name` and `parent`, with the worker that holds it, the names of its `context` files and `logs`, and whether it `landed`; `workers` lists each stored worker by `name`, `role`, `units`, `agent_type`, `model`, and `effort`; `questions` lists each researcher's question, with its `answer` once one is stored; `documents` lists each planning document by `name`; `handoffs` lists each handoff note by `session`.
- Refused: none beyond the shared ones.

#### `pass-move`

- Opener: "For every `pass move` call, optimize for a move the pass's Next guard chose."
- Template:

  ```bash
  runbook pass move --runbook [rb] <<'JSON'
  {"to": "[align | size | gather | settle | ask | write | verify | exit]"}
  JSON
  ```

- Response: on `"ok": true` the pass you left has ended; read the reference named for `to`, as `settle.md`.
- Refused: `move_not_legal`, `gate_unmet`, each -> its file.

#### `wait-set`

- Opener: "For every `wait set` call, optimize for a stored wait that tells a fresh planner what planning stands still for."
- Template, one object of the three:

  ```bash
  runbook wait set --runbook [rb] <<'JSON'
  {"on": "answer", "from": "[user | caller]"}
  JSON
  ```

  ```json
  {"on": "delegate", "note": "[what the delegate was asked, in a few words]"}
  {"on": "mission", "record": "[the id of the mission's side record]"}
  ```

- Refused: `not_planning`, `record_missing`, each -> its file.

#### `wait-clear`

- Opener: "For every `wait clear` call, optimize for a stored wait that is empty once nothing is waited on."
- Template: `runbook wait clear --runbook [rb]`, no data.
- Refused: `not_planning` -> its file.

#### `reopen`

- Opener: "For every `reopen` call, optimize for a plan that returns to planning only on the user's word."
- Template: `runbook reopen --runbook [rb]`, no data.
- Response: on `"ok": true`, planning stands at the settle pass; read `settle.md`.
- Refused: `not_closed`, `run_live`, each -> its file.

#### `validate`

- Opener: "For every `validate` call, optimize for stored data that fills every part the plan's form requires, with parts that agree."
- Template: `runbook validate --runbook [rb]`, no data.
- Refused: `validation_problems` -> its file.

#### `publish`

- Opener: "For every `publish` call, optimize for a plan-mode file that holds the rendered plan byte for byte, shown to the user once."
- Terms: plan-mode file (entry).
- Holds, as numbered steps around the call:
  1. Enter plan mode where it is off. Take the plan-mode file's path from the harness's plan mode message.
  2. Run the call.
  3. On `"ok": true`, call ExitPlanMode.
  - Where the harness refuses the call itself: run `validate` -> read the file at the path `status` gives as `plan` with your file-reading tool -> write every character of it to the plan-mode file with your file-writing tool, in the same order, with nothing added, cut, or reworded -> run the call again.
  - The plan-mode file is changed by these steps alone. Every change to the plan goes in through `plan set`, `record set`, or `worker set`, and the call then runs again.
- Template:

  ```bash
  runbook publish --runbook [rb] <<'JSON'
  {"plan_mode_file": "[the plan-mode file's absolute path]"}
  JSON
  ```

- Refused: `not_at_exit`, `open_records`, `validation_problems`, each -> its file.

#### `approve`

- Opener: "For every `approve` call, optimize for a recorded approval of exactly the text the user approved."
- Holds: run it only after ExitPlanMode returned approval.
- Template: `runbook approve --runbook [rb]`, no data.
- Response: on `"ok": true`, read `hand-over.md`.
- Refused: `not_published`, `plan_changed`, `plan_mode_file_changed`, `open_records`, `no_unit`, each -> its file.

#### `record-add`

Drafted in full in section 5.2. It is the home of what every field of every record kind holds.

#### `record-set`

- Opener: "For every `record set` call, optimize for a record that reads as the newest evidence leaves it."
- Holds: pass the id and only the fields that change, each filled as `record-add.md` describes it. Send each field whole, an array with every entry it keeps; an empty array clears the stored one. A status move takes the evidence object its row names.
- Template:

  ```bash
  runbook record set --runbook [rb] <<'JSON'
  {"id": "[the record's id]",
   "[a field of the record's kind]": "[its new value, whole; repeat for each field that changes]"}
  JSON
  ```

  The status moves, each a whole object:

  ```json
  {"id": "[the intent record's id]", "status": "confirmed",
   "confirmed_by": {"who": "[who confirmed]", "words": "[their words, quoted]"}}
  {"id": "[a must-verify record's id]", "status": "checked",
   "known": {"text": "[what the check showed]", "source": "[the path and line, the URL, or the command that showed it]"}}
  {"id": "[a must-determine record's id]", "status": "answered",
   "decision": {"text": "[the answer, as a settled choice]", "source": "[said | shown | inferred]", "where": "[where it was said or shown, or what it was inferred from]"}}
  {"id": "[a side record's id]", "status": "landed",
   "commit": {"sha": "[the SHA the report gave]", "subject": "[the commit's subject]"}}
  {"id": "[an intent, decision, or contract record's id]", "status": "[open | confirmed | fixed]"}
  ```

- Response: `created` lists the id of each record the move wrote.
- Refused: `record_missing`, `status_move_made`, `parent_cycle`, each -> its file.

#### `record-drop`

- Opener: "For every `record drop` call, optimize for records that hold nothing evidence has contradicted."
- Template:

  ```bash
  runbook record drop --runbook [rb] <<'JSON'
  {"id": "[the record's id]"}
  JSON
  ```

- Refused: `record_missing`, `unit_has_units`, `unit_has_files`, each -> its file.

#### `record-list`

- Opener: "For every `record list` call, optimize for working from the records as stored, each cited by its id."
- Template: `runbook record list --runbook [rb]`, no data.
- Response: `records` holds every record with its `kind`, `id`, and fields, in the order added. Take each id you pass to another call from here.
- Refused: none beyond the shared ones.

#### `tools`

- Opener: "For every `tools` call, optimize for one call per repository the plan changes."
- Template:

  ```bash
  runbook tools --runbook [rb] <<'JSON'
  {"path": "[an absolute path inside the repository]"}
  JSON
  ```

- Response: `repository.root` and `repository.trunk` are that repository's root and trunk. Where `repository.trunk_source` is anything but `origin/HEAD`, add a must-verify record for the trunk. `tools` lists the ids of that repository's tool records.
- Refused: none beyond the shared ones.

#### `waves`

- Opener: "For every `waves` call, optimize for a first wave as wide as fixed contracts allow."
- Terms: hotspot, a file or function two or more units rewrite.
- Holds, as what to do with each response field, then run the call again after each change:
  - `open_contracts`: fix each contract it names as holding units back, by the guard "wait" below.
  - `hotspots`: sort each by the guard "hotspot" below.
  - `waves` and `widest`: the passes read them.
  - Done when the call answers `"ok": true`, every contract left in `open_contracts` waits on a value the work itself must find, and every hotspot is split or left whole by its guard.
  - Guard "wait": interface -> fix the contract, name it as provides and consumes, remove the wait; real behavior -> keep the wait, move that check into a unit after both; the same function or region -> sort the hotspot.
  - Guard "declaration": three or more units share declarations or a type checker runs on commit -> a contracts unit alone in the first wave; only tests need something to call -> a local test double; otherwise -> a contracts unit.
  - Guard "hotspot": each unit owns a different region as `path#region` -> leave it whole, one wave; each changes one function and two or more the same -> leave it whole, in sequence, by a wait; otherwise -> split by ownership in three steps (module units, one integrator unit, tests split the same way).
  - Two units left in sequence stay two units.
  - Where the isolation size record answers `one-at-a-time`, the unit the most units wait on runs first.
- Template: `runbook waves --runbook [rb]`, no data.
- Refused: `no_unit`, `waves_problems`, each -> its file.

#### `plan-set`

- Opener: "For every `plan set` call, optimize for plan fields a fresh executor acts on holding nothing else."
- Template. Send only the fields that change, each one whole.

  ```bash
  runbook plan set --runbook [rb] <<'JSON'
  {"title": "[what changes, and for whom]",
   "goal": "[the finished state in one sentence, complete enough to hand to a goal tracker as it stands]",
   "branch": "[the branch the work happens on, and the branch it builds on]",
   "glossary": [{"term": "[a term, label, or abbreviation the plan uses that a fresh reader lacks]",
                 "meaning": "[what it means here, in one line]"}],
   "early_stops": "[each point at which the work may stop early and count as done, with what shows it; or none]",
   "starting_state": "[the state the work starts from: what exists, what is absent, and the commit planning read]",
   "perspective": "[who the executor is for this work and what it optimizes for]",
   "task": "[the work in two or three sentences, as an order the executor carries out]",
   "read_first": [{"document": "[an absolute path outside the run book, or a URL]", "sections": "[the sections to read, by heading]"}],
   "amendments": ["[one change made after a first approval, with who agreed; leave the field out before one]"],
   "unchanged_modules": [{"name": "[a module the plan leaves alone that a unit reads or calls]", "path": "[its path]"}],
   "contracts_none": "[only where no contract record exists: what was read to know the change meets no boundary]",
   "coordinator_agent_type": "[the agent type whose description claims running an approved plan, as the tool record names it]",
   "conventions": ["[one rule every worker follows, such as the commit message form; one per entry]"],
   "messages": [{"event": "[what happens, such as a unit landing]",
                 "from": "[who sends]", "to": "[who receives]",
                 "holds": "[what the message holds, in full]"}],
   "escalation_kinds": ["[a kind of question, beyond a contract found wrong, that goes up to the advisor]"],
   "waves": [{"wave": [the wave's number, from the stored order],
              "before": "[what must hold before the wave starts, with the command that shows it; or none]",
              "create": ["[each exact command that makes a workspace for a worker of this wave; leave the list empty where none is made]"],
              "ends_when": "[the command run once every worker of the wave has landed, with its passing result]"}],
   "finish": {"on_trunk": "[the work that needs every landing, cleanup and deletions for one; or none]",
              "simplify": [true where a tool record names a skill that simplifies landed code | false],
              "suites": [{"command": "[a suite's command, run once on the trunk]", "result": "[its passing result]"}]},
   "tooling": [{"command": "[a check the plan names]", "result": "[its result on the branch as it stands]", "date": "[the day it was run, as YYYY-MM-DD]"}],
   "constraints": "[what the change keeps, what it leaves standing, and each act that waits for a person's word, a push for one]",
   "invitations": "[each choice left to the executor, and what it sends back when evidence contradicts the plan]",
   "suite": {"command": "[the one suite run before the work is declared done]", "result": "[its passing result]"},
   "person_checks": [{"steps": "[a check left to a person, as steps]", "result": "[what the person sees when it passes]"}],
   "repositories": [{"root": "[the repository's root, as tools returned it]",
                     "name": "[a short name; unit records cite it]",
                     "ships": "[its place in the shipping order, and the contract that sets that order]",
                     "reaches": "[how the other side's change reaches it: a published version, a pinned commit, a linked checkout]",
                     "rules": "[branch naming, commit form, and review requirements that differ from the other repositories; or none]",
                     "checks": [{"command": "[a check run from this root]", "result": "[its result on the trunk as it stands]", "date": "[YYYY-MM-DD]"}]}],
   "sessions": [{"name": "[the session part's name: letters, digits, dots, underscores, and hyphens, starting with a letter or a digit]",
                 "units": ["[each unit that part holds, in order]"]}]}
  JSON
  ```

- Fill: leave out each field the pass's add-ons do not ask for. A value given as a result is copied from a known record, never recalled.
- Refused: none beyond the shared ones.

#### `plan-read`

- Opener: "For every `plan read` call, optimize for acting on the plan as stored."
- Template: `runbook plan read --runbook [rb]`, no data.
- Response: `plan` holds every plan field, null where unset. The units, contracts, stories, and decisions are records; read them with `record list`.
- Refused: none beyond the shared ones.

#### `worker-set`

- Opener: "For every `worker set` call, optimize for one stored worker whose reader can start from its object, its units' records, and nothing else."
- Template, one object by role. Send the whole object each time; to change a stored worker, send it again under the same name.

  ```bash
  runbook worker set --runbook [rb] <<'JSON'
  {"name": "[the worker's Roster name]",
   "role": "[worker | integrator]",
   "agent_type": "[the agent type the coordinator starts it as]",
   "model": "[the model, chosen by choosing-models.md]",
   "effort": "[the effort, chosen by choosing-models.md]",
   "work": "[one sentence: what it builds or changes]",
   "units": ["[each unit record's name it holds, in the order it works them; a unit that holds units stands for every unit under it]"],
   "summary": "[what it builds, in a few words]",
   "checks": {"command": "[the command that runs only the tests this worker adds or changes, through the runner's file or name filter]",
              "result": "[its passing result]"},
   "hook_runs": "[what the commit hook runs, by name: its formatter, linter, and type check]",
   "commit_rule": "[only where lane is left out: the commit rule, through the repository's hooks, with the message form]",
   "skills": "[each skill that bears on this work, by exact name; leave the field out for none]",
   "delegates": "[each agent it may spawn, in the order they run, each with its model and effort, chosen by choosing-models.md; leave the field out for none]",
   "provisioning": "[the commands that install what its checks need in a new workspace; leave the field out for none]",
   "lane": "[only where the isolation size record names a mechanism: the lane's name]",
   "base": "[with lane: the state its workspace starts from, the trunk as its wave begins or the lane it stacks on]",
   "workspace": ["[with lane: each exact command by which the mechanism gives this lane a workspace from its base]"],
   "isolation_rules": "[with lane: what in this setup keeps this worker's changes apart from every other worker's, and each rule of it the worker follows]",
   "landing_steps": "[with lane: each step by which this setup commits in a workspace and lands the change on the trunk, with its exact commands]",
   "early_start": {"wave": [with lane: the number of the earlier wave whose create step makes this workspace; leave the field out for none],
                   "sync": "[the command that brings the trunk's new commits into the workspace once a unit it waits on lands]"}}
  JSON
  ```

  ```json
  {"name": "[the researcher's Roster name]", "role": "researcher",
   "agent_type": "[as above]", "model": "[as above]", "effort": "[as above]",
   "work": "[one sentence: what it finds out]",
   "wave": [the number of the wave it starts in],
   "summary": "[what it answers, in a few words]",
   "question": "[the unknown to settle, what counts as an answer, and each input it reads: a planning document by name, a unit's context file by the unit's name and the file's name, or another researcher's answer by that researcher's name]",
   "consumed_by": "[the unit that builds on the answer]"}

  ```

- Fill: store a worker only for an agent that works a unit of the plan or answers a question for the run. A delegate you start during planning is stored nowhere, and neither is a session that works the plan itself.
- Refused: `record_missing`, `worker_has_files`, each -> its file.

#### `worker-drop`

- Opener: "For every `worker drop` call, optimize for a Roster that lists only workers the waves still need."
- Template:

  ```bash
  runbook worker drop --runbook [rb] <<'JSON'
  {"name": "[the worker's Roster name]"}
  JSON
  ```

- Refused: `worker_missing`, `worker_has_files`, each -> its file.

#### `worker-read`

- Opener: "For every `worker read` call, optimize for reading one worker's assignment only when a step or a question names that worker."
- Template:

  ```bash
  runbook worker read --runbook [rb] <<'JSON'
  {"name": "[the worker's Roster name]"}
  JSON
  ```

- Response: `worker` is the stored object; `holds` names the units it works, in order, each read with `unit read`; `plan` holds the glossary, constraints, and conventions it relies on. For a researcher `holds` is empty, and `answer` is null until its answer is stored.
- Refused: `worker_missing` -> its file.

#### `unit-read`

- Opener: "For every `unit read` call, optimize for reading one unit's record, notes, and files only when a step or a question names that unit."
- Template:

  ```bash
  runbook unit read --runbook [rb] <<'JSON'
  {"unit": "[the unit's name, as record list, status, or a worker's holds gives it]"}
  JSON
  ```

- Response: `unit` is the record; `worker` is the stored worker that holds it, or null; `contracts` are the records it provides or consumes; `plan` holds the glossary, constraints, and conventions; `notes` holds what was written on this unit, oldest first; `context` and `logs` name its files; `landing` is its landing, or null; `units` names the units it holds and `ancestors` the units it is under, each read under its own name.
- Refused: `record_missing` -> its file.

#### `unit-note`

- Opener: "For every `unit note` call, optimize for a note the next agent on that unit can carry on from."
- Template:

  ```bash
  runbook unit note --runbook [rb] <<'JSON'
  {"unit": "[the unit's name]",
   "note": "[what changed, by path; each check run, with its result; each decision, with its reason; what remains]"}
  JSON
  ```

- Refused: `record_missing` -> its file.

#### `document-put`

- Opener: "For every `document put` call, optimize for one free text file from planning that a later reader needs whole and no field holds."
- Holds: the input is the object on its first line, one blank line, then the content as it will stand.
- Template:

  ```bash
  runbook document put --runbook [rb] <<'TEXT'
  {"name": "[a file name that says what it holds, such as render-findings.md; any name but readiness.md]"}

  [the content, whole]
  TEXT
  ```

- Refused: `body_missing` -> its file.

#### `document-read`

- Opener: "For every `document read` call, optimize for reading a planning document a step, a question, or your material names."
- Template:

  ```bash
  runbook document read --runbook [rb] <<'JSON'
  {"name": "[the document's name, as status lists it]"}
  JSON
  ```

- Response: the text starts below the blank line.
- Refused: `document_missing` -> its file.

#### `context-put`

- Opener: "For every `context put` call, optimize for one file that bears on one unit's work, whole, under a name its reader is given."
- Holds: the input is the object on its first line, one blank line, then the content as it will stand.
- Template:

  ```bash
  runbook context put --runbook [rb] <<'TEXT'
  {"unit": "[the unit the file bears on: for a planner, the unit whose work reads it; for that unit's own agent, its unit]",
   "name": "[a file name that says what it holds, such as fallback-table.tsv]"}

  [the content, whole]
  TEXT
  ```

- Refused: `body_missing`, `record_missing`, each -> its file.

#### `context-read`

- Opener: "For every `context read` call, optimize for reading a unit's context file that a step, a question, or your material names."
- Template:

  ```bash
  runbook context read --runbook [rb] <<'JSON'
  {"unit": "[the unit whose context holds the file]",
   "name": "[the file's name, as unit read lists it under context]"}
  JSON
  ```

- Response: the content starts below the blank line.
- Refused: `record_missing`, `context_missing`, each -> its file.

#### `answer-put`

- Opener: "For every `answer put` call, optimize for one answer the unit that builds on it can use without asking the researcher anything."
- Holds: the input is the object on its first line, one blank line, then the answer as it will stand. To change an answer, send it again whole.
- Template:

  ```bash
  runbook answer put --runbook [rb] <<'TEXT'
  {"worker": "[your own Roster name]"}

  [the answer, whole]
  TEXT
  ```

- Refused: `body_missing`, `worker_missing`, each -> its file.

#### `answer-read`

- Opener: "For every `answer read` call, optimize for reading a researcher's answer that a step, a question, or your material names."
- Template:

  ```bash
  runbook answer read --runbook [rb] <<'JSON'
  {"worker": "[the researcher's Roster name]"}
  JSON
  ```

- Response: the answer starts below the blank line.
- Refused: `worker_missing`, `answer_missing`, each -> its file.

#### `log-put`

- Opener: "For every `log put` call, optimize for raw output kept where a later reader of the run finds it."
- Template:

  ```bash
  runbook log put --runbook [rb] <<'JSON'
  {"name": "[a file name that says which command's output it is; any name but coordinator-log.md where unit is left out]",
   "source": "[the absolute path of the output file, outside the run book]",
   "unit": "[the unit whose work produced the output; leave the field out for output that belongs to no one unit, such as a whole suite's or a researcher's]"}
  JSON
  ```

- Response: `file` is the path the log is stored at; cite it where your report rests on that output.
- Refused: `record_missing` -> its file.

#### `handoff-write`

- Opener: "For every `handoff write` call, optimize for a note the next session starts from holding only it and the plan."
- Template:

  ```bash
  runbook handoff write --runbook [rb] <<'JSON'
  {"session": "[the name of the session part you close, as the plan's sessions field names it]",
   "starts_at": "[the part the next session starts at]",
   "landed": [{"sha": "[a commit this part landed]", "subject": "[its subject]", "base": "[its base SHA]"}],
   "state": "[each branch and workspace still open, and what git status --short prints in each; or none]",
   "waiting_on": "[the review, deploy, job, or answer the next session needs, and the command or page that shows it arrived; or none]",
   "learned": ["[one fact found during the work that the plan lacks, with its source]"],
   "changed": ["[one contract or decision changed since the first approval, through a reopen and a new approval, as its record states it now]"],
   "open": ["[one question still unanswered, with the options and who can answer]"],
   "first_step": "[the one command the next session runs after it reads this note, and its expected result]"}
  JSON
  ```

- Fill: send every field. A list with nothing to report is an empty list, and a text field with nothing to report holds `none`.
- Refused: `session_missing` -> its file.

#### `handoff-read`

- Opener: "For every `handoff read` call, optimize for starting a session part from what the part before it left."
- Template:

  ```bash
  runbook handoff read --runbook [rb] <<'JSON'
  {"session": "[the name of the session part that ended before yours]"}
  JSON
  ```

- Response: `handoff` holds the note's fields. Run its `first_step` first, and hold its `learned` and `changed` above the plan's fields where they differ.
- Refused: `session_missing`, `handoff_missing`, each -> its file.

#### `run-start`

- Opener: "For every `run start` call, optimize for one open run per approved plan."
- Template: `runbook run start --runbook [rb]`, no data.
- Response: `waves` is the order of the run; start on wave 1.
- Refused: `run_not_startable` -> its file.

#### `run-check`

- Opener: "For every `run check` call, optimize for one logged result per check the plan names."
- Template:

  ```bash
  runbook run check --runbook [rb] <<'JSON'
  {"command": "[the command that ran, as run]",
   "result": "[passed | failed]",
   "detail": "[the output line that decided it]",
   "story": "[the id of the story whose check it is; leave the field out for a check on the whole]"}
  JSON
  ```

- Refused: `run_not_live`, `record_missing`, each -> its file.

#### `wave-end`

- Opener: "For every `wave end` call, optimize for a wave closed only once each of its units has a landing record."
- Template:

  ```bash
  runbook wave end --runbook [rb] <<'JSON'
  {"wave": [the number of the wave now running]}
  JSON
  ```

- Response: `run` `running` with `wave` says start that wave; `run` `finishing` says go to Finishing.
- Refused: `run_not_running`, `wave_mismatch`, `units_not_landed`, each -> its file.

#### `run-finish`

- Opener: "For every `run finish` call, optimize for a run closed only with every story's check passing."
- Template: `runbook run finish --runbook [rb]`, no data.
- Refused: `run_not_finishing`, `stories_unchecked`, each -> its file.

#### `run-stop`

- Opener: "For every `run stop` call, optimize for a stopped run that says in your caller's words why it stopped."
- Template:

  ```bash
  runbook run stop --runbook [rb] <<'JSON'
  {"why": "[the words of the answer that ended the run]"}
  JSON
  ```

- Refused: `run_not_stoppable` -> its file.

#### `worker-spawn`

- Opener: "For every `worker spawn` call, optimize for a record of each started agent, made before any other act."
- Holds: address every later message to that worker by the `agent_id` you recorded.
- Template:

  ```bash
  runbook worker spawn --runbook [rb] <<'JSON'
  {"worker": "[the worker's Roster name]",
   "agent_type": "[the agent type the spawn used]",
   "agent_id": "[the agent ID the spawn returned]",
   "model": "[the model passed on the spawn]",
   "effort": "[the effort passed on the spawn]"}
  JSON
  ```

- Refused: `run_not_running`, `worker_missing`, `worker_active`, `attempts_spent`, `paths_overlap`, each -> its file.

#### `worker-report`

- Opener: "For every `worker report` call, optimize for a record of each report's first line as the worker wrote it."
- Template:

  ```bash
  runbook worker report --runbook [rb] <<'JSON'
  {"worker": "[the worker's Roster name]",
   "first_line": "[the report's first line, as written; or the words no report where the agent ended without one]"}
  JSON
  ```

- Response: `status` is what the report made of the worker: `running` after a line that opens `landed`, `blocked`, `answered`, or `failed`.
- Refused: `run_not_live`, `worker_not_reporting`, each -> its file.

#### `unit-land`

- Opener: "For every `unit land` call, optimize for one landing record per unit, made from the SHAs its worker's report gave."
- Holds: make one call for each `unit` line of the report, with the base SHA of its base line. Where the report gives no base SHA, send your caller the report's first line as a question under the caller's mark, and send the worker no message, since it has ended. On `"ok": true`, make no further read of the trunk for the landed SHA.
- Template:

  ```bash
  runbook unit land --runbook [rb] <<'JSON'
  {"unit": "[the unit's name, from its unit line]",
   "base": "[the base SHA the report gives]",
   "landed": "[the SHA of that unit line]",
   "branch": "[the branch the report names; leave the field out where it names none]",
   "rebase": "[none | clean | resolved; leave the field out where the report states no rebase outcome]",
   "resolved_files": ["[each file the report names as resolved; only where rebase is resolved]"]}
  JSON
  ```

- Response: keep `landing` for your report.
- Refused: `run_not_live`, `record_missing`, `unit_has_units`, `already_landed`, `no_repository`, `commit_unknown`, `no_trunk`, `not_on_trunk`, `base_not_ancestor`, each -> its file.

### 2.2 Handling references

Each file is its heading, one sentence naming what the response's fields identify, and the act below. Where an act differs by caller, the file holds a guard block with one arm per caller. "Caller's mark" is the coordinator's `[^?]`. "Your caller" is whoever started the reader; a session that works a plan itself reads it as the user, asked by `asking.md`, and leaves the mark out.

| file | what the agent does |
| --- | --- |
| `command_unknown` | Read `calls.md` for how a command's reference is named -> take the command's words from the Call part of that reference -> run the call again. |
| `argument_missing` | Add the `argument` the response names, which is `--runbook [rb]` -> run the call again. |
| `input_missing` | The object did not arrive. Pass it through a heredoc with a quoted delimiter, or through `--from` as `calls.md` states -> run the call again. |
| `input_not_json` | Rebuild the object from the template of the command's reference, or of your role's file where the call stands written out there, with every bracket replaced and every string in double quotes -> run the call again. |
| `input_not_object` | Send exactly one object with nothing after it. For `document put`, `context put`, and `answer put`, send the object alone on the first line, one blank line, then the content -> run the call again. |
| `field_missing` | Add the `field` the response names, filled as its bracket in the command's reference describes -> run the call again. |
| `field_unknown` | Take `field` out, or send the object of the kind or the role that holds it, as the command's reference shows -> run the call again. |
| `field_invalid` | Set `field` to a value its bracket in the command's reference allows -> run the call again. |
| `runbook_missing` | Set `--runbook` to the path `open` returned or your prompt gave -> run the call again -> where it repeats, send whoever started you the response. |
| `state_missing` | As `runbook_missing`. |
| `path_unreadable` | Where `path` is one you supplied, repair it -> run the call again. For a path you did not supply, send whoever started you the response. |
| `path_unwritable` | As `path_unreadable`. |
| `lock_busy` | Run the same call once more. |
| `stage_closed` | Guard by reader. A planner with a request to change the plan: read `sort-request.md`. A coordinator: send the change up to your caller under the caller's mark, and change nothing. A session that works the plan itself: put the change to the user by `asking.md`, and on a yes read `sort-request.md`. |
| `not_planning` | The plan is out for approval or closed. Store no wait until ExitPlanMode returns; after a rejection, take the `exit` pass's Next guard. |
| `not_at_exit` | Run `status` -> read the reference of the pass it names -> carry on at that pass's first step. |
| `validation_problems` | For each problem, take the arm of its `code`, then run the refused call again. `plan_field_missing`: set `field` with `plan set`. `record_field_missing`: set `field` on the record `id` with `record set`. `worker_field_missing`: store `worker` again with `worker set`, `field` filled. `unit_without_worker` or `unit_in_several_workers`: store the workers again so one worker holds `unit`. `owns_outside_parent`: set `owns` on `unit` with `record set` so that `path` lies inside what its parent owns, or widen the parent's `owns`. `worker_waits_on_other`: store the workers again so that `unit` goes to a worker that starts after `waits_on` lands, or to the worker that holds `waits_on`. `wave_steps_missing` or `wave_steps_unknown`: run `waves`, then set the plan's `waves` field with one entry per wave of the order it returns. `consumer_unknown`: store `worker` again with `consumed_by` naming a unit record. `session_unit_unknown` or `unit_without_session`: set the plan's `sessions` field so each unit sits in one session. `repository_block_missing`: add an entry for `root` to the plan's `repositories` field. `waves_problem`: read `refused/waves_problems.md` and act on `problem`. `wave_paths_overlap`: read `waves.md` and sort `path` as a hotspot. `isolation_unnamed`: `pass move` to `gather` and take its isolation step. |
| `move_not_legal` | Run `status` -> read the reference of the pass it names -> take that reference's Next guard. |
| `gate_unmet` | For each name in `unmet`, take its arm, then run the move again. `no_confirmed_intent`: the align pass's asking steps. `no_story`: add a story record by `story-form.md`. `size_unanswered`: answer each question in `records` by the size pass's guard. `assumed_remains`: settle each record in `records` by the gather pass's settling step. `must_verify_open`: in gather, run each record's check; in settle, `pass move` to `gather`; in ask, `pass move` to `settle` and take its Next guard. `must_determine_open`: `pass move` to `ask`, or in ask put each record in `records` to the user. `no_unit`: read `gather-units.md` and cut the units. `waves_problems`: read `refused/waves_problems.md` and act on `problems`. `no_open_must_verify` or `no_open_must_determine`: take the settle pass's Next guard again from its next arm. `validation_problems`: read `refused/validation_problems.md` and act on `problems`. |
| `record_missing` | Run `record list` -> take the id or the unit's name as it stands there -> run the call again. A worker, which runs no `record list`: copy the unit's name from the `holds` list `worker read` returned -> run the call again -> where it repeats, report `blocked:` with the response. |
| `unit_has_units` | The unit holds units. On `record drop`: drop each unit it holds first, or keep the record. On `unit land`: land each unit it holds that the report covers, by that unit's own name, as `unit read` lists them. |
| `unit_has_files` | The unit has a note, a context file, a log, or a landing. Keep the record and change it with `record set`; work that replaces it goes in as a new unit record. |
| `parent_cycle` | The `parent` you set sits under the unit itself. Set `parent` to a unit that `unit read` does not list under it, or leave the unit where it was. |
| `not_closed` | The plan is still in planning. Make the change through the pass `status` names. |
| `run_live` | A run is open. Ask the user, by `asking.md`, whether to stop it. On yes, have the run stopped with `run stop`, by a message to the coordinator where one runs and by your own call where none does, then run `reopen` again. On no, hold the request until the run ends. |
| `open_records` | `pass move` to `settle`, from stage published and from the exit pass alike. Each record in `records` is settled from there, at gather or at ask. |
| `not_published` | Publish first, by the `exit` pass's guard. |
| `plan_changed` | Run `publish` again, so the user approves the plan as stored now. After two such rounds, show the user the response and stop. |
| `plan_mode_file_changed` | As `plan_changed`. |
| `no_unit` | Planning has cut no unit. `pass move` to `gather` where that move is legal, otherwise to `align` and forward, and cut the units by `gather-units.md`. |
| `id_taken` | A record has that name. Change it with `record set`, or choose another name where yours is a different thing. |
| `size_exists` | Change the record `id` names with `record set`. |
| `status_move_made` | The record already reads `status`. Make no further call for it. |
| `waves_problems` | For each problem, take the arm of its `code`, then run `waves` again. `wait_names_no_unit`: set the wait on `unit` to a name `record list` shows, or add the unit it means. `contract_not_recorded`: add the contract record `contract` names, or set the unit's provides and consumes to a recorded name. `units_cycle`: turn one wait among `units` into a contract, by the guard "wait" of `waves.md`. `path_owned_twice`: sort `path` by the guard "hotspot" of `waves.md`. |
| `worker_missing` | Guard by reader. A planner or an advisor: run `status` and take the name from `workers`. A coordinator: as `run_not_live`. A worker or a researcher: copy the name from your prompt, exactly -> run the call again -> where it repeats, report `blocked:` with the response. |
| `worker_has_files` | The researcher has a stored answer. Keep it under the same name and role, and change its other fields with `worker set`. |
| `document_missing` | Run `status` and take the name from `documents`. A worker or a researcher, which runs no `status`: copy the name from your material, exactly -> run the call again -> where it repeats, report `blocked:` with the response. |
| `context_missing` | Take the file's name from the `context` list that `unit read` of that unit returns -> run the call again. Where the list lacks it, the work that hands it on has not landed: a worker waits for the coordinator's message that the unit landed, and any other reader reports it to whoever started it. |
| `answer_missing` | That researcher has stored no answer yet. A worker waits for the coordinator's message that the answer is in. Any other reader reads it once `status` shows the answer under `questions`. |
| `body_missing` | Rebuild the input: the object on its first line, one blank line, then the content. |
| `session_missing` | Run `plan read` and take the session's name from the plan's `sessions` field. |
| `handoff_missing` | The part before yours left no note. Start from `plan read`, `record list`, and what `git log` shows since the plan's starting state, and say in your first message that no note was found. |
| `run_not_startable` | Guard on `run`. `running` or `finishing`: an agent before you opened this run; run `status` and carry on from the wave and each worker's status that `run` holds. Otherwise: return at once, reporting `run` and the response. |
| `run_not_live` | Send your caller the call and the response, whole, as a question under the caller's mark, and carry on with every step that does not rest on it. |
| `run_not_running` | `finishing`: go to Finishing. Otherwise as `run_not_live`. |
| `wave_mismatch` | Take `wave` as the wave now running, and close that one. |
| `units_not_landed` | Wait for the report of the worker that holds each unit in `units`, and of each researcher in `workers`. A session that works the plan itself records its own landing with `unit land` first. |
| `run_not_finishing` | `running`: close each remaining wave by its end condition. Otherwise report the run's state under Undone. |
| `stories_unchecked` | Run the check of each story in `records` and log it with `run check`. A check that fails goes to your caller as a question; leave the run open. |
| `run_not_stoppable` | The run is closed already. Report its state. |
| `worker_active` | Message the agent just started to stop at once and change nothing. Where `status` is `landed`, every unit it holds landed before this run: carry on without it. Otherwise report the worker's `status` to your caller under the caller's mark. |
| `attempts_spent` | Only a start after a report of `failed` counts toward a worker's two starts, so this reason means the worker failed on its second attempt; a report of `blocked:` spends no start (CLI 3.27). Message the agent just started to stop at once and change nothing -> send your caller one question under the caller's mark: stop the run, or stop it and reopen the plan. On either answer, let the running workers land, run `run stop` with the answer's words, and return your report, with the reopen under Undone where the answer chose it. |
| `paths_overlap` | Message the agent just started to stop at once and change nothing -> start no replacement for it -> send your caller the response, whole, with the two workers' names, under the caller's mark -> keep every other worker of the wave running. |
| `worker_not_reporting` | `not_spawned`: record the spawn with `worker spawn`, then run the report again. Any other `status`: the report stands recorded; carry on. |
| `already_landed` | Keep the landing record you hold. Make no further call for that unit. |
| `no_repository` | As `run_not_live`. |
| `no_trunk` | As `run_not_live`. |
| `commit_unknown` | Compare `sha` with the report's `base` line and its `unit` lines -> where you copied it wrong, run the call again with the SHA as the report gives it -> otherwise send your caller the call, those lines, and the response, under the caller's mark. Send the worker no message; it has ended. |
| `not_on_trunk` | As `commit_unknown`. |
| `base_not_ancestor` | As `commit_unknown`. |

### 2.3 Pass references

#### `align`

- Opener: "For every align pass, optimize for an intent record and story records the user confirmed in their own words."
- Entered: the skill loads, or a later pass or `sort-request` sends planning here with the intent record set to open.
- Terms: reading, one meaning the request can hold for the problem the work solves or the result the user expects.
- Steps, one step per message:
  1. Take `[rb]`. Where your prompt names a run book created for you, that path is `[rb]`: run `status`. Otherwise run `open`.
  2. Fetch `story-form`.
  3. Add the intent record and the story records `story-form` calls for, from the request's own account of the work, with `record add`. Hold each answer the request supplies for step 7.
  4. Look for AskUserQuestion in your own tool list, a deferred tool counted. Add a tool record with the job `asking` that says whether the session holds it, and show that.
  5. Find the readings: list each phrase two people could take to mean different code or a different result. Run every read, check, and measurement whose result holds under every reading still open, each by `delegate-question`. Evidence goes into a question and never answers it. Done when each has run once or runs in the background.
  6. Show the intent and story records, then ask what the work is, by `asking`: one question on whether the records say what the work is where no reading is open, otherwise one question per open reading with its meanings as options.
  7. Write each answer into the records with `record set`, and show the changed records. Repeat 5 to 7 until the user confirms the records as last shown, then set the intent record to confirmed with who confirmed and their words, and show both.
- Rules: ask here only what the work is; every other question waits as a must-determine record. While the intent record reads open, add no size, unit, or contract record, set no plan field, and run nothing whose result holds under only one open reading. A sketch or a note made here that later passes need whole goes in with `document put`. Open each later message that presents the plan with the confirmed records and who confirmed them.
- Next: `pass move` to `size`.

#### `size`

- Opener: "For every size pass, optimize for two answers taken from what the records already hold, before any unit is cut."
- Entered: align ends, or gather sends planning here.
- Steps:
  1. Run `record list`. Answer each question by its guard and add a size record for each with `record add`, the count or the quoted words that decided it as its `fact`.

     ```text
     repos    | 2 or more repositories hold a file the story or known records
                name as changing = several
              | otherwise = one
     sessions | a story or known record names an event outside the session that
                the work waits on = several
              | otherwise = one
     ```

  2. On a later entry, change a size record whose answer differs with `record set`.
- Rules: who works the plan, how many units it has, which units hold units of their own, and whether workers need isolation are read after the gather pass cuts the units; estimate none of them here.
- Next: `pass move` to `gather`.

#### `gather`

Drafted in full in section 5.1.

#### `settle`

- Opener: "For every settle pass, optimize for each unknown sorted to the one place that can close it."
- Entered: gather ends, a later pass sends an unknown here, or `reopen` returned planning here.
- Terms: plan-changing fork (entry).
- Steps:
  1. Sort each unknown and each plan-changing fork met so far by the guard, adding each record with `record add`.

     ```text
     settle
       | every result of it stays inside one unit record's owned paths
           = leave it to whoever works that unit, in that unit's settle field
       | only the work observes it
           = a plan arm: the fork written into the plan with the act under each
             result, and a must-determine record for each act only the user chooses
       | a source or a check not yet run settles it
           = a must-verify record, with the check
       | otherwise, a choice between approaches included
           = a must-determine record, with each approach's tradeoff
     ```

  2. Run `status` and read `open`.
- Next:

  ```text
  next
    | open.must_verify holds an id = pass move to gather
    | open.must_determine holds an id = pass move to ask
    | otherwise = pass move to write
  ```

#### `ask`

- Opener: "For every ask pass, optimize for each open choice answered by the one who owns it, with its evidence in front of them."
- Entered: settle ends with a must-determine record open.
- Steps:
  1. Put the open must-determine records to the user in grouped rounds, each with its evidence by path, by `asking`.
  2. Set each record to answered with its answer, with `record set`. A question the request directs you to settle yourself is answered by you, with `inferred` as the decision's `source` and what you inferred it from as its `where`.
  3. Where the answer names what gives workers the isolation guarantee, add the isolation size record from it.
- Next:

  ```text
  next
    | an answer changed the text of the intent record or a story record
        = pass move to align
    | an answer added a must-verify or must-determine record, or contradicts
      a known record
        = pass move to settle
    | otherwise = pass move to write
  ```

#### `write`

- Opener: "For every write pass, optimize for stored fields an executor acts on holding nothing else."
- Entered: settle or ask ends with no must-verify and no must-determine record open, or verify sends planning here.
- Steps:
  1. Run `status` and read `form` and `worked_by`. Run `record list`.
  2. Fetch `write-plan`, and each add-on whose condition holds: `write-units`, `write-workers`, and `write-coordination` where `worked_by` is `coordinator`; `write-lanes` where the isolation size record names a mechanism; `write-repositories` where repos answers `several`; `write-sessions` where sessions answers `several`.
  3. Complete the records. Set each story record's check, each contract record's statement, and each unit record's work, with `record set`.
  4. Where `worked_by` is `coordinator`, store each worker and each researcher with `worker set`. Store every one of them now, so each agent's material is complete before the run starts.
  5. Set the plan's fields with `plan set`.
  6. Run `validate`.
- Rules: every word an executor needs stands in a field. Write a field whole each time it changes. State each thing in the one field that holds it, and in no other.
- Next:

  ```text
  next
    | this pass added a must-verify or must-determine record, for an unknown
      or a plan-changing fork that writing met
        = pass move to settle
    | otherwise = pass move to verify
  ```

#### `verify`

- Opener: "For every verify pass, optimize for a plan that reads right to an executor holding only its data, on sources that are still current."
- Entered: write ends.
- Steps:
  1. Have each source a known record cites read again at the head of the branch the work builds on, and each open branch and pull request listed that changes a path a unit record owns, each by `delegate-question`. Bring each known record's `read_on` up to the reread with `record set`.
  2. Read the plan as its executor would, holding nothing else: `plan read`, `record list`, and where `worked_by` is `coordinator` each worker with `worker read` and each unit it holds with `unit read`. Test on what they return: each story record matches what the user confirmed and its subject is a person, by `story-form`; each contract the change meets is stated in full; each field holds something the executor acts on, two or more agents rely on, or the approval rests on.
  3. Fetch each add-on whose condition holds, by the same conditions the `write` pass routes on with `verify-` in place of `write-`, and test each check it lists.
  4. Run `validate`.
- Next:

  ```text
  next
    | a reread source differs from its known record, or an open branch or
      pull request changes a path a unit record owns
        = drop each such known record and add a must-verify record in its
          place -> pass move to gather
    | a check an add-on marks "back to gather" fails = pass move to gather
    | a test of step 2 fails, or a check an add-on marks "back to write"
      fails = pass move to write
    | otherwise = pass move to exit
  ```

#### `exit`

- Opener: "For every exit pass, optimize for a plan that reaches its approver as an exact copy, once everything it waits on is back."
- Entered: verify ends with every check passing.
- Steps: take the guard.

  ```text
  exit
    | another agent started you, and no delegate you started still runs
        = run validate -> on "ok": true, send whoever started you the run
          book's absolute path, the plan's goal, each contract at the
          plan's edge by name, and each question still open, by message
          where your tool list holds a message tool and as your output
          otherwise -> stop, with plan mode and ExitPlanMode left to the
          session's main agent
    | a delegate you started still runs
        = store the wait with wait set -> wait for it to return -> write
          what it returned into the records -> take this guard again
    | otherwise
        = run publish
  ```

- Rules: ask for a plan's approval only through ExitPlanMode.
- Next, by what ExitPlanMode returned:

  ```text
  return
    | a rejection whose feedback changes the intent record or a story record
        = pass move to align
    | any other rejection
        = pass move to settle, with the feedback as the unknowns it raises
    | approval
        = run approve
  ```

### 2.4 Add-on references

Every line below is an instruction the file holds. "From" names the section of today's files whose directives the file carries, each kept in meaning; the directive ledger of the restructure checks them one by one. A `write-` add-on holds judgment a bracket cannot: which fields this condition calls for, and how to decide their content. The bracket text of each field stays in the command reference.

#### `gather-units`

- Opener: "For every cut of the work into units, optimize for units that each hold one topic, commit green alone, and meet their neighbours through contracts stated in full."
- Terms: behavior, waits on, wave, unit check, heavy plan, module map (today's `several-units.md`, Terms; topic, work unit, and foundation stand in the entry).
- Holds:
  - Cut the units: the six steps of "Cut the units", with `record add` for each unit record, and the guard "unit that cannot commit green alone".
  - A unit may hold units. Cut a unit into inner units where the request's own words name it as a plan, a phase, or an initiative of its own, or where four or more units would serve one story record. Give each inner unit the holding unit's name as `parent` and `owns` inside what the holding unit owns; a wait and a worker's `units` may then name the holding unit for all of them. Where cutting the inner units needs reads you have not made, read `delegate-unit.md`.
  - Only a unit that holds no unit is worked. Write `behaviors`, `owes`, `settle`, and every other work field on those units alone.
  - Find each boundary: walk every story through the change; the five kinds of boundary stories skip.
  - Add a contract record for each boundary, with one unit as with many. Note for the write pass what was read where a change meets no boundary.
  - Fix what a read can settle: write each contract from the consuming side, state it in full by the five points, and set it to fixed with `record set` once nothing in it waits on the work. Give open reads to delegates by `delegate-question`, all in one message.
  - Place each detail: the guard "place detail", and the list its last arm holds.
- From: `several-units.md` Gather, "Cut the units", "Find each boundary", "Fix what a read can settle", "Place each detail"; `SKILL.md` gather steps 4 to 6.

#### `gather-tools`

- Opener: "For every tool the gather pass found, optimize for a plan that changes only where the tool changes what the plan says."
- Holds: one section per job, each with its rules and its fallback: commit hooks, task runner, tracker, memory store, skills in the session. A tool the session's rules or the repository's docs name for a job outranks a detected one for that job.
- From: `tool-leverage.md`, whole; `readiness-file.md`, "What a record holds", second line.

#### `gather-workers`

- Opener: "For every plan a coordinator runs, optimize for a run whose every structural choice was made during planning."
- Terms: coordinator, worker, integrator, researcher, advisor, reader, hand-off, landing record (today's `workers.md`, Terms). A worker works a unit of the plan or answers a question for the run; a delegate you start while planning is neither.
- Holds: the nine bullets of `workers.md` Gather, with `unit land` named where the landing check is named; the guard "place material" and the list its last arm holds.
- From: `workers.md` intro, Terms, Gather, "Sort the material".

#### `gather-lanes`

- Opener: "For every plan whose workers run side by side, optimize for lanes whose every act is stated in the mechanism's own terms."
- Terms: trunk, mechanism, lane, lane name, base (today's `lanes.md`, Terms).
- Holds: the bullets of `lanes.md` Gather from "Give each worker one lane" to the end, with reads run by `delegate-question`.
- From: `lanes.md` intro, Terms, Gather apart from its isolation guard.

#### `gather-repositories`

- Opener: "For every plan that changes two or more repositories, optimize for a plan that writes down everything that crosses between them."
- Holds: the six bullets of `several-repositories.md` Gather, with `tools` run once per repository.

#### `gather-sessions`

- Opener: "For every plan that takes a handoff, optimize for a boundary the next session crosses holding only the plan and a note."
- Holds: the four bullets of `several-sessions.md` Gather.

#### `write-plan`

- Opener: "For every plan whose fields you set, optimize for data a fresh executor acts on from its fields alone."
- Holds:
  - The fields every plan takes: `title`, `goal`, `tooling`, `constraints`, `suite`, and `glossary` for each term a fresh reader lacks. A lean plan adds `branch`. A brief plan adds `early_stops`, `starting_state`, `perspective`, `task`, and `invitations`. `contracts_none` goes in only where no contract record exists.
  - A lean plan's one unit record takes `edits`, `test_first`, `check`, `commit`, and `known_in_advance`; its contract records take `relied_on_by` and `change`.
  - Each story record takes its `check`, with each way the check could pass with the defect present and what closes that.
  - A line made for one unit alone that whoever works it must follow, such as how a known kind of conflict resolves or a step to run before a type check, goes in that unit's `further`, under a label that says what the line is. `settle` holds only what the worker decides alone, and `known_in_advance` only facts.
  - The lines of `plan-lines.md`: the reader, the work, landing and shipping, the landing record, the page.
  - To see how a filled run book comes out, you may read an earlier run book in the directory that holds `[rb]`, with `status`, `plan read`, and `record list` under `--runbook` naming it. Change nothing there, and copy no name or content from it.
- From: `plan-lines.md`, whole; `plan-brief.md` and `plan-lean.md`, the text above each template.

#### `write-units`

- Opener: "For every plan with two or more units, optimize for units stated as what each makes true, against contracts a consumer could paste."
- Holds: `several-units.md` Write: each contract record takes `declared_in`, `statement`, `language`, and `data`, and `open_detail` where it reads open; each unit record takes `makes_true`, `behaviors`, `owes`, `settle`, and `known_in_advance`; `unchanged_modules` names each module a unit reads or calls and the plan leaves alone.
- From: `several-units.md` Write.

#### `write-workers`

- Opener: "For every worker you store, optimize for an object its one reader can start from, holding it, its units' records, and its prompt."
- Terms: pair, one model at one effort level.
- Holds:
  - The five rules of `workers.md` "Run-book files", as rules on the worker object: one reader per object; nothing in it that the coordinator needs; nothing another worker needs.
  - An input one unit's worker reads whole goes in with `context put` on that unit. An input a researcher reads whole, such as a list it works through, goes in with `document put`, and its `question` names it.
  - The pair for each worker: chosen by `choosing-models` after the worker's other fields and its units' records; a pair the user named stored as a `decision` record with `source` `said`; no stored pair for the coordinator; and what `settle` holds for the worker's model, numbered steps for a worker on haiku.
  - A question inside one unit's owned paths, where a check catches a wrong answer, goes in that unit's `settle` field.
  - A worker works every unit it holds before it reports, and it starts in the wave of the earliest of them. Give one worker units of two or more waves only where each of the later ones waits on no unit another worker holds.
- From: `workers.md` "Run-book files", "The pair for each worker", the last paragraph of "Escalation", "Contracts and unit entries" first bullet; `run-book-file.md`, the text around each fence.

#### `write-coordination`

- Opener: "For every coordination field you set, optimize for steps a coordinator carries out with no judgment call left in them."
- Holds: `workers.md` Waves, Messages with its eight rows, Shared conventions, and "The coordinator's steps", as rules for the plan fields `coordinator_agent_type`, `waves`, `messages`, `conventions`, `escalation_kinds`, and `finish`; the second bullet of "Contracts and unit entries".
- From: `workers.md` Write apart from what `write-workers` takes.

#### `write-lanes`

- Opener: "For every lane you write, optimize for a worker object whose lane fields state every act in the mechanism's own commands."
- Holds: `lanes.md` Write, as rules for the worker fields `lane`, `base`, `workspace`, `isolation_rules`, `landing_steps`, `early_start`, and `provisioning`, and for the `create` list of each wave; the isolation guarantee stated once, in `isolation_rules`, in the words the entry file glosses it with.
- From: `lanes.md` Write; `lane-block.md`, the text above its templates.

#### `write-repositories`

- Holds: `several-repositories.md` Write; one entry of the plan's `repositories` field per repository, in shipping order; each unit record takes `repository`.
- From: `several-repositories.md` Write; `repo-block.md`, the text above its template.

#### `write-sessions`

- Holds: `several-sessions.md` Write; one entry of the plan's `sessions` field per part, each naming its units.
- From: `several-sessions.md` Write; `handoff-note.md`, the text above its template.

#### `verify-units`, `verify-workers`, `verify-lanes`, `verify-repositories`, `verify-sessions`

- Each opens "For every verify pass on [its topic], optimize for checks that each fail on one named defect."
- Each holds the checks of its topic's Verify section in today's file that a reader must judge, in two lists headed "Back to gather" and "Back to write". A check that `validate` or `waves` already makes is left out (decision-10).
- From: the Verify section of `several-units.md`, `workers.md`, `lanes.md`, `several-repositories.md`, `several-sessions.md`.

### 2.5 Moment references

#### `calls`

- Opener: "For every `runbook` call you make, optimize for one call whose data a person can read and whose answer you act on from its first line."
- Holds:
  - Before the first call of a command, read its reference in this directory: the command's words joined by hyphens, as `record-add.md`. Read it once per context.
  - Pass data as one JSON object through a heredoc with a quoted delimiter. Pass the run book as `--runbook [rb]` on every command but `open`.
  - Where the harness refuses a call that carries a heredoc, write the same text to a file under `/tmp` with your file-writing tool and pass `--from [that file]`.
  - Supply and read a run book's content through these commands alone, and write no file inside a run book. Use your own file tools for files outside the run book.
  - A started agent that runs a `runbook` command gets the prefix in its prompt, and this directory's absolute path where it reads a reference.
  - Read the first line of every response, by the guard below.
- Template: the call form, shown once.

  ```bash
  runbook [command] --runbook [rb] <<'JSON'
  [one JSON object, from the command's reference]
  JSON
  ```

- Guard:

  ```text
  response
    | "ok" is true
        = act on its fields as the command's reference says
    | the same command has answered "ok": false after two repairs
        = stop -> send whoever started you the call and its last response
    | otherwise
        = read refused/[the response's reason].md in this directory -> do
          what it says
  ```

- Every reason has one file under `refused/`, named for it. A command reference's Refused part lists the reasons that command adds to the ones any command can return.

#### `story-form`

- Opener: "For every story record you write or test, optimize for a story whose subject is a person and whose Done when someone can observe."
- Holds: the form, the subject test with its three rewrites and four places to look, how many stories a request takes, and what a story checks.
- From: `writing-user-stories.md`, whole; `SKILL.md` align step 3, the story count.

#### `asking`

- Opener: "For every question you put to someone, optimize for a question its reader can answer from the question alone."
- Terms: asking call, one AskUserQuestion call holding one to four questions.
- Holds:
  - The guard, tested in this order (spec G32):

    ```text
    answer
      | the request states the answer, or states that the user confirms
          = take it as the user's answer
      | another agent started you, or the request says nobody answers
          = store the wait with wait set, from caller -> send the records and
            the open questions to whoever started you, by message where your
            tool list holds a message tool and as your output otherwise ->
            stop, and write nothing further until an answer arrives
      | your tool list holds AskUserQuestion
          = store the wait with wait set, from user -> ask in an asking call
      | otherwise
          = show that the session holds no AskUserQuestion -> store the wait
            -> put the questions in a message that ends the turn
    ```

  - The five rules of today's "Asking the user": each question stands alone; an artifact goes in the `preview` field; every open question in one call, four at most; a skill's wording where one words questions; approval through ExitPlanMode alone.
  - Message text carries what you show and report, and ends with no question to the user.
  - When the answer arrives, run `wait clear`.
- From: `SKILL.md` "Asking the user"; the answer guard of align step 6.

#### `sort-request`

- Opener: "For every request that arrives beside the plan, optimize for a request that stands in the records before the next step runs."
- Entered: the user or whoever started you asks for something other than an answer to what the pass put to them.
- Steps:
  1. Run `status`, and note `stage`, `pass`, and `wait`.
  2. Sort by the guard.

     ```text
     sort request
       | stage is approved, and it changes the plan
           = where status gives the run as running or finishing, have it
             stopped with run stop, on the user's word -> run reopen ->
             add the change to the plan's amendments field -> where it
             changes the intent record or a story record, pass move to
             align, otherwise carry on at settle
       | it changes what the work is: the intent record or a story record
         would read differently with it
           = write it into those records with record set, the intent record
             set to open -> pass move to align
       | it is foundation for this plan
           = add a side record for it -> run delegate-mission on it now
       | no path it names appears in a unit record's owns or in a known record
           = add a side record for it -> run delegate-mission on it now, on
             paths no planned unit owns
       | otherwise
           = ask its sender which it is, by asking
     ```

  3. Show which arm the request took, and the pass planning carries on at.
- Ends: the request stands in the records. Next: after an arm that moved the pass, that pass; otherwise the pass step 1 noted, from its first step.
- From: `SKILL.md` "Sort a request", and its last line on a change after approval (spec G8).

#### `delegate-question`

- Opener: "For every read, check, measurement, or piece of research a pass needs, optimize for an answer that arrives with the source it rests on."
- Holds: the guard (no spawning tool or it fits one tool call -> do it yourself; two or more repositories -> one delegate each; otherwise one delegate); the three steps, with the wait stored by `wait set` and cleared by `wait clear`; a delegate is no worker, so store nothing for it with `worker set`; each cited finding becomes a known record and each uncited one a must-verify record, with `record add`; a finding or a design a later reader needs whole goes in with `document put`, or with `context put` where one unit's work alone needs it.
- From: `SKILL.md` "Delegate a question".

#### `delegate-mission`

- Opener: "For every piece of side work or pre-foundational work, optimize for work that lands apart from planning and stands in the records when it reports."
- Holds: the guard (two or more repositories or topics -> one mission for each, under a side record of its own; no spawning tool -> do it yourself; otherwise the steps); the four steps, with `wait set` on the side record, `record set` to landed with its commit on the report, and for pre-foundational work a known record plus a must-verify record in place of each known record read from the paths it changed; the report line of 0.6; a report that opens `blocked:` goes to whoever started you by `asking`, with the side record's text changed to carry the question (spec G24), and the answer goes into the prompt of a fresh delegate on the same mission.
- From: `SKILL.md` "Delegate a mission".

#### `delegate-unit`

- Opener: "For every unit whose own units a delegate cuts, optimize for inner units that stay inside the unit's owned paths and meet the rest of the plan only through the contracts at its edge."
- Terms: holding unit, a unit record that other unit records name as `parent`; edge, the contracts a holding unit provides and consumes.
- Entered: `gather-units` names a unit that takes units of its own, and cutting them needs reads you have not made.
- Holds:
  - The skip rule: with no spawning tool, or where you hold what the cut needs, cut the inner units yourself, each added with `parent` set.
  - The steps: add the holding unit's record with its `changes` and `owns`, and a contract record for each boundary at its edge, fixed where a read settles it -> store the wait with `wait set`, on `delegate` -> start one delegate per holding unit, all in one message -> carry on with your own pass while they are out -> on each report, run `record list`, then `wait clear` once none is out, then `waves`.
  - The delegate's prompt holds the run book's absolute path, the command prefix in full, the absolute path of `[refs]`, the holding unit's name, and these lines: "Read `calls.md`, `record-add.md`, and `gather-units.md` in that directory. Cut the unit named above into units, and add each with `record add`, with `parent` set to that unit and `owns` inside what it owns. Add a contract record for each boundary between them, a known record for each fact you cite, and a must-verify or must-determine record for each unknown. Change no record you did not add, and run no `pass move`. Report the names you added and each record you left open."
  - A delegate that ended without its report is followed by a fresh one with the same prompt and the line "Units of this unit may already be recorded; run `record list` and add only what is missing." After two such starts, cut the rest yourself.
  - An inner unit may hold units in turn; the same steps apply at each depth.
- From: today's reference on parts of a plan, its Gather part and its delegation procedure, rewritten for one run book (section 4 maps that file); `SKILL.md` size step 3.

#### `hand-over`

- Opener: "For every approved plan you hold, optimize for work that starts under whoever the run book says works it, before any edit of yours."
- Terms: `[refs]`, the directory this file is in.
- Steps:
  1. Where you hold only the plan's text, take `[rb]` and the command prefix from its Glossary, and read `calls.md` in this directory. Run `status`, and read `stage`, `worked_by`, and `documents`.
  2. Take the guard.

     ```text
     hand over
       | stage is anything but approved
           = run approve -> take this guard again
       | worked_by is session
           = read work-session.md and follow it; start no coordinator
       | worked_by is coordinator, and your tool list holds a tool that
         starts agents
           = steps 3 and 4
       | otherwise
           = show the user the status response and that this session cannot
             start the plan's agents, and stop
     ```

  3. Read each document `status` lists with `document read`. Read no worker and no unit now.
  4. Run `plan read`. Start the agent its `coordinator_agent_type` names, once, in the background, before any edit, on sonnet at medium, or on the pair the user named for the coordinator. Its prompt holds the run book's absolute path, the command prefix in full, the absolute path of `[refs]`, the plan's `goal`, and nothing else of the plan. Then read `advise.md`.
- From: `hand-over.md` intro, guard, "Start the coordinator".

#### `advise`

- Opener: "For every question a running coordinator sends up, optimize for an answer from the plan, sent by message, with a person's questions put to the person."
- Holds: the bullets of today's "Advise the coordinator", with these changes. A question that names a worker or a unit is answered after `worker read` of that worker and `unit read` of the unit. A question marked as a person's goes to the user by `asking`. An answer that binds a unit's work is also stored on that unit with `unit note`, the question with it. Where the coordinator returned a report that opens on its questions, answer them and start a fresh coordinator with the prompt of `hand-over` step 4 followed by the answers; it carries on from what `status` shows. Where an answer would change a contract or any other record, the run ends first: tell the coordinator to stop the run, or run `run stop` yourself where none runs, then read `sort-request.md`, which reopens the plan for the change and a new approval.
- From: `hand-over.md` "Advise the coordinator".

#### `choosing-models`

- Opener: none; the page opens on when to read it and its aim, the cheapest model that can do the job.
- Holds: the plugin's one guidance on an agent's model and effort. The user's own instructions come first. Then: the choice among haiku, sonnet, and opus from the finished prompt; effort; when fable, max, and xhigh are allowed; what the prompt states for each model; and what follows a failed check.

#### `worker-prompt`

- Opener: "For every prompt you compose for an agent you start, optimize for a prompt that holds the agent's name, where its instructions are, and nothing it can read for itself."
- Holds:
  - The form, in this order: the `Effort` line; the `Hi` line; Perspective, one sentence from the worker's `work`; Task, the lines below; Context, the plan's `goal` and the absolute path of the directory the worker works in, which is its workspace where a wave's `create` step made one and the repository's root otherwise; Target Outcomes, "your report opens as your instructions say".
  - The Task lines for a worker or integrator: "Your name in this run is `[name]`. `runbook` stands for `[the prefix in full]`, and the run book is `[rb]`. Read `[the absolute path of this directory]/worker.md` and follow it." For a researcher the last line names `researcher.md`.
  - For a worker or researcher on haiku, the Task opens with the `prose` line `choosing-models` gives.
  - Hand over nothing of the worker's material. Pass the model and effort the worker's `status` entry names on the spawn call.
  - A replacement for a worker that failed or reported `blocked:` gets the same prompt, then each answer given to its predecessor's questions. It works in the same workspace.
- From: `workers.md` Prompts; `agents/work-coordinator.md` "Running a wave", the prompt parts and the prompt for a part of the plan.

### 2.6 Role references

#### `worker`

Drafted in full in section 5.3.

#### `researcher`

- Opener: "For every question you are started to answer, optimize for an answer the unit that builds on it can use without asking you anything."
- Calls written out, with `[your name]` and `[rb]` as the only brackets: `worker read`. Named by path, each read before its first call: `answer-put.md` for the answer; `document-read.md`, `context-read.md`, and `answer-read.md` for each input your `question` names; `context-put.md` for a data file the consuming unit reads; `log-put.md` for raw output worth keeping.
- Holds: read your object; settle `worker.question` to what it says counts as an answer; change no file of any repository; write the answer with `answer put` under your own name; a data file the unit in `worker.consumed_by` reads goes in with `context put` on that unit; raw output worth keeping goes in with `log put`, its `unit` field left out; you keep no notes, so a researcher started after you under your name starts from the question; report once to the coordinator, opening on the answer in one line; a refused call -> read `refused/<its reason>.md` in the directory this file is in.

#### `work-session`

- Opener: "For every approved plan you work yourself, optimize for one commit that makes each story's check pass, from the plan file alone, with the run recorded."
- Holds:
  1. Read `calls.md`. Run `status`. Work from the rendered plan: where you do not hold its text, read the file at the path `status` gives as `plan` with your file-reading tool. Take your unit's name from `units` in the same response.
  2. Run `unit read` for your unit. Where `notes` holds entries, a session worked here before you: carry on from the newest. Where the plan splits its Work by session and lists a part before yours, run `handoff read` for that part.
  3. Run `run start`.
  4. Work the unit as the plan's Work part states it: load each skill its known-in-advance line names; follow each further line it holds; write the failing test its test-first line pins and see it fail; make each edit it lists; run its check; commit by its commit line. Note the commit you started from and the commit you made.
  5. Keep what Constraints says to keep. An act it marks as waiting for a person's word waits.
  6. Where your commit is on the trunk, record the landing with `unit land`, from those two commits. Where it sits on a branch that a person merges, record no landing, and say so in your report.
  7. Run each story's check under Verification, then the suite, once each, and record each with `run check`, a story's check under the id the plan shows ahead of that story. Report each result with its command.
  8. Close the run: `wave end` for wave 1, then `run finish`.
  9. Where the plan lists your session part, write its note with `handoff write`.
  - You are stored as no worker: run no `worker` command. What you write sits with your unit: a note after each commit and each decision with `unit note`, a file a later session reads with `context put`, and raw output worth keeping with `log put` under your unit's name. Output of the whole suite goes in with `log put` and no `unit`.
  - A contract or a fact you find wrong goes to the user as a question, by `asking.md`. Where the answer changes the plan, read `sort-request.md`.
- From: `plan-lean.md`, the Run line and the Work part's fixed sentences; `handoff-note.md`.

### 2.7 The agent file, `agents/work-coordinator.md`

- Frontmatter: no `model` or `effort` key, since each spawn call passes both. Otherwise as today, with "read only what `runbook handover` prints, the design artifacts and the list of paths" replaced by "follow the `hand-over` reference", and the prompt it asks for holding the run book's absolute path, the command prefix, the references directory's absolute path, and the plan's goal.
- Opener: today's first paragraph, kept.
- Terms: run book and `[rb]`; `runbook`, the prefix your prompt gives; `[refs]`, the references directory your prompt gives; plan, the fields `plan read` returns with the records `record list` returns; worker; your caller; judgment call; trunk; landing record; isolation guarantee; caller's mark `[^?]` and standing question `[!?]`.
- Commands: before your first `runbook` call, read `[refs]/calls.md` and follow it. Change nothing the run book stores beyond what the run commands record.
- Starting: run `status` and take the guard (`worked_by` other than `coordinator` -> return; no tool that starts agents -> return; otherwise `plan read` and `record list`, once each, and each document the plan's `read_first` names -> `run start` -> wave 1). The standing lines kept: hold the plan's facts as settled; hold every worker's material as its reader's and read none of it; one todo item per worker; absolute paths; a skill only where the plan names it.
- Running a wave: take the wave's entry of the plan's `waves` field in order: confirm `before`, run each command of `create`, start each worker of the wave that `status` does not give as `landed`. A worker is of the wave that holds the earliest of its units, in the order `run start` returned, and a researcher of the wave its `wave` field names. Start every agent of a wave in one message, each in the background. The agent-type guard. Read `[refs]/worker-prompt.md` and compose each prompt as it states. When a spawn returns its agent ID, record it with `worker spawn` before any other act.
- While agents run: wait for reports; send only what the plan's `messages` field gives for the event and the answers Asking yields.
- Reports: every final report of a worker or an integrator opens `landed <SHA> <subject>` or `blocked: <question>`, then `base <SHA>` and one `unit <name> <SHA>` line for each unit it worked; a researcher's opens on its answer. Record each report's first line with `worker report`, as written, then take the arm of the `status` it returns.
  - `running`, after a line that opens `landed`: record the landing with `unit land`, one call for each unit the report names -> close its todo item -> send each message the `messages` field gives for a landing.
  - `answered`: close its todo item -> send each message the `messages` field gives for an answer.
  - `blocked`: stop only the workers the question touches -> Asking.
  - `failed`, after a failed check, any other opening, or no report: start one fresh agent under the same name, as `worker-prompt.md` states for a replacement -> `worker spawn`. Send the agent that reported no message; it has ended.
  - Once every unit of the wave has a landing record, run the wave's `ends_when` command, close the wave with `wave end`, and start the next. Add no review round, no second check, and no worker `status` does not list.
- Asking: the four-arm guard, kept, with the plan's `escalation_kinds` naming the further kinds that go up. One question per message. When the answer arrives, relay it word for word to each running worker it binds. A worker that reported `blocked:` has ended: start one fresh agent under its name, as `worker-prompt.md` states for a replacement, and record it with `worker spawn`. An answer that changes a contract or any other record ends the run: message each running worker whose units provide or consume it to stop at once, let the others land, run `run stop` with the answer's words, and return your report with the change under Undone. The send guard's second arm, rewritten: you hold no message tool, the send fails, or every remaining step waits on an unanswered question -> let the running workers finish -> return your report, opening on the questions, and leave the run open. You have no tool that asks a person.
- Finishing: do the work the plan's `finish.on_trunk` names. Where `finish.simplify` is true, send your caller "every worker landed; the simplify run is yours" and wait for its answer. Run each command of `finish.suites`, each story record's check, and the plan's `suite`, once each, and record each with `run check`. The check guard. Keep the output of each of those commands with `log put`. Where the plan's `sessions` field lists the part you close, write its note with `handoff write`. Push, publish, or post only where a plan field holds the exact command or content. The close guard, with `run finish` and `run stop`.
- The report: the four parts, kept, with one line per landed unit from its landing record, and each question asked with its answer.
- Cut: the worked example (plan, Decisions, "Coordinator"); the `plan.md` edit step (decision-16); the exit-4 arm (decision-26); the event table, whose spawn, report, check, and wave-end rows became four command references and whose question, answer, and note rows have no command (CLI section 4); the prompt parts, which became `worker-prompt`.

## 3. The entry file

`skills/runbook/SKILL.md` holds these parts, in this order, and nothing more.

1. Frontmatter: `name` and the `description` as they stand today.
2. The opener, as it stands today.
3. Terms, each one two or more references use: executor, run book, plan, plan-mode file, record, planning document, topic, work unit, boundary, contract, foundation, isolation guarantee, plan-changing fork, pass, delegate, worker, spawning tool, whoever started you, asking tool, show, `[rb]`. The plan is glossed as what the run book stores: the plan's fields, the records, and the workers. A worker is glossed as an agent that works a unit of the approved plan or answers a question for the run, and a delegate as an agent you start while planning.
4. The command and the references:
   - the prefix in one fenced block, and "`runbook` below stands for it; write it out in full in every call";
   - where `${CLAUDE_SKILL_DIR}` shows unexpanded, put the skill's base directory in its place;
   - where `uv` is missing, the install command;
   - the home template, written as `${user_config.runbook_home}`, and the plugin data directory, written as `${CLAUDE_PLUGIN_DATA}`, each on a line of its own, for `open.md` to copy from: a reference opened with a file tool reaches its reader with such a string unfilled [?], and CLI 3.1 refuses an unfilled `plugin_data` as `field_invalid`;
   - "`[refs]` is `${CLAUDE_SKILL_DIR}/references`. Every file named below and in those files is a path inside it; open each with your file-reading tool when a step names it, and read it whole before the next act."
   - "Read `[refs]/calls.md` now, and follow it for every call."
5. Standing through every pass, one line each:
   - Every plan has a run book, a plan with one unit included.
   - Until approval, change nothing outside the run book, and change the run book through `runbook` commands alone. The plan-mode file receives the plan by `publish` alone. Work the user asks for mid-planning goes by `sort-request.md`.
   - Write each pass's results as records when they arrive, and gather only what an open record or the align pass's readings step asks for.
   - Free text a later reader needs whole, made in any pass, goes into the run book with `document put`, or with `context put` where it bears on one unit alone.
   - Whenever what the pass waits on changes, store it with `wait set`, and with `wait clear` once nothing is waited on.
   - Planning that stopped starts again from the run book: run `status`, read the reference of the pass it names, and start at that pass's first step, on what `wait` names.
   - Where a message arrives mid-pass that asks for anything other than an answer to what the pass put to its sender, read `sort-request.md` before the pass's next step.
   - Where plan mode is on and the harness refuses a call that writes: with a user in the session, ask the user to lift plan mode, carry on with every step that writes nothing, and hold each write until it is lifted; otherwise send the refusal to whoever started you (spec G35).
   - Entering plan mode and asking a person belong to the session's main agent alone. Where another agent started you, your questions go to whoever started you, and your plan goes back by the first arm of the `exit` pass.
   - A pass ends when the `pass move` its Next guard chose answers `"ok": true`.
6. The passes: a table of the eight passes in order, each with what it settles in a few words and its file, as `align.md`.
7. Moments: a table of `story-form.md`, `asking.md`, `sort-request.md`, `delegate-question.md`, each with the moment it serves in one line.
8. Start: "Read `[refs]/align.md`."

It holds no pass's steps, no procedure's steps, no command's fields, no add-on's name, no role reference's name, and no reason's name. An add-on is named by the pass that routes it, a command reference by the rule in `calls.md`, a handling reference by the line in the command reference, and every other moment or role reference by the file section 1 lists for it.

## 4. Map from today's files

"Cut" names the decision that cuts. "Data in" is the constraint of 0.1, which removes every instruction about filling or reading Markdown.

### `skills/runbook/SKILL.md`

| section | goes to |
| --- | --- |
| frontmatter; opener | `SKILL.md` parts 1 and 2 |
| The `runbook` command: prefix, expansion, `uv` | `SKILL.md` part 4 |
| the delegate's prefix | `calls` |
| the file guard, the edit block and its example | cut: data in; `show`, `read`, `put`, and `edit` are removed (CLI section 4), and `calls` holds the one rule that replaces them |
| the script's own files | `calls` |
| the heredoc refusal | `calls` |
| the JSON line and the exit-code guard | `calls`, as the response guard; per-code acts to the handling file of each reason any command can return |
| Terms | `SKILL.md` part 3; `reading` to `align`; `asking call` to `asking`; `line` becomes `record` (decision-25) |
| Terms: judge item | cut: decision-27, no command prints one; each judge condition stands as a rule or a test in its pass reference |
| Standing through every pass | `SKILL.md` part 5 |
| Lines: the field table | `record-add` |
| Lines: the three status changes | `record-set` |
| The run book; Open the run book | `align` step 1; `open` |
| Publish the plan | `publish`; its `check` arm becomes the hand-written copy followed by `publish` (CLI section 4) |
| Asking the user | `asking` |
| Loops the passes call, intro | cut: the entry file's Moments table replaces it |
| Sort a request | `sort-request` |
| Delegate a question | `delegate-question` |
| Delegate a mission | `delegate-mission` |
| The passes, intro: `next`, judge items, what to read | cut: decision-27 |
| The passes, intro: how a pass closes | `SKILL.md` part 5, last line; `pass-move` |
| 1. Align | `align`; the answer guard to `asking`; the story count to `story-form` |
| 2. Size | `size`; step 3 cut with subplans, its test moved to `gather-units` and its loop to `delegate-unit`; step 4 cut: decision-27 |
| 3. Gather | `gather`; steps 4 to 6 to `gather-units`; step 7's repair to `refused/waves_problems`; the Ends gate cut: decision-10, the script holds it |
| 4. Settle | `settle` |
| 5. Ask | `ask` |
| 6. Write | `write`; the bracket-filling rules and the file-name guard cut: data in, the script renders and names each file |
| 7. Verify | `verify` |
| 8. Exit | `exit`; the approval arm to `approve` and `refused/plan_changed`; the last line to `sort-request` and `reopen` |

### `skills/runbook/references/`

| file and section | goes to |
| --- | --- |
| `example-coordinated-plan.md`, `example-lean-plan.md` | cut: plan, Decisions, "Example plans"; `write-plan` points at earlier run books in their place |
| `hand-over.md` intro and guard; Start the coordinator | `hand-over`; the `handover` command cut (CLI section 4) |
| `hand-over.md` Advise the coordinator | `advise`; "resume the same coordinator" cut: decision-6 |
| `lanes.md` intro, Terms | `gather-lanes`; "lane entry" and "lane file" cut: data in, one worker object renders both |
| `lanes.md` Gather, the isolation guard | `gather` step 7 |
| `lanes.md` Gather, the rest | `gather-lanes` |
| `lanes.md` Write; Verify | `write-lanes`; `verify-lanes` |
| `plan-lines.md`, all five sections | `write-plan` |
| `several-repositories.md` Gather; Write; Verify | `gather-repositories`; `write-repositories`; `verify-repositories` |
| `several-sessions.md` Gather; Write; Verify | `gather-sessions`; `write-sessions`; `verify-sessions` |
| `several-units.md` intro | `gather-units` opener; its second paragraph cut: plan, Decisions, "Rationale sentences" |
| `several-units.md` Terms | topic, work unit, foundation to `SKILL.md`; hotspot to `waves`; the rest to `gather-units` |
| Cut the units; Find each boundary; Fix what a read can settle; Place each detail | `gather-units` |
| Turn waits into contracts; Widen the first wave; Sort each hotspot | `waves` |
| `several-units.md` Write; Verify | `write-units`; `verify-units`; the module map's layout cut: data in |
| `subplans.md`, whole | cut as a concept, since a unit holds units through its `parent` field. The test for a subplan goes to `gather-units` as the test for a unit that holds units; "Delegate a subplan" becomes `delegate-unit`, rewritten for one run book; its main-agent paragraph is `SKILL.md` part 5; its Write and Verify bullets go with the nested run book |
| `tool-leverage.md`, whole | `gather-tools` |
| `workers.md` intro, Terms, Gather, Sort the material | `gather-workers` |
| `workers.md` the file names | cut: data in, the script names each rendered file |
| Run-book files; The pair for each worker | `write-workers` |
| Roster | cut: data in, the Roster renders from the stored workers; its content rules are the brackets of `worker-set` |
| Waves; Messages; Shared conventions; The coordinator's steps | `write-coordination` |
| Prompts | `worker-prompt` |
| Escalation | the agent file, Asking; its last paragraph to `write-workers` |
| Contracts and unit entries | first bullet to `write-workers`, second to `write-coordination` |
| `workers.md` Verify | `verify-workers` |
| `writing-user-stories.md`, whole | `story-form` |

### `skills/runbook/assets/`

Each file stays as a render layout of the script. The table says where its words go.

| file and section | goes to |
| --- | --- |
| every bracket text, of every template | the bracket of the field that fills it: `plan-set`, `worker-set`, `record-add`, `handoff-write` |
| every sentence above or between the fences, of every template | cut: data in, apart from the rows below |
| `plan-brief.md` and `plan-lean.md`, the parts table and which parts are conditional | cut: decision-10, `validate` holds it as `plan_field_missing`; `write-plan` lists the fields by form |
| `plan-brief.md`, the Run line for a coordinator-worked plan | stays in the layout as the one instruction, in one form for every plan: "Run: read `[the absolute path of the skill's references directory]/hand-over.md` and follow it before any edit." (CLI 9.2) |
| `plan-lean.md`, the Run line and the Work part's fixed sentences | the layout keeps a Run line of the same words; the instructions go to `work-session` |
| `plan-brief.md`, the Prompts part | `worker-prompt` |
| `plan-brief.md`, the Escalation part | the agent file, Asking |
| `plan-brief.md`, the Glossary's `run book`, `runbook`, coordinator's log, and advisor lines | the layout, computed (CLI 1.5); their instructions to `calls` and the agent file |
| `run-book-file.md`, the header's fixed lines and the unit body's fixed sentences | `worker` |
| `run-book-file.md`, the researcher body | `researcher` |
| `lane-block.md`, the lane file's fixed lines: isolation, leave undone, commit and land, report | `worker`, its lane section |
| `lane-block.md`, the finish block's fixed sentences | the agent file, Finishing |
| `repo-block.md` | brackets only, to `plan-set` |
| `handoff-note.md` | brackets to `handoff-write`; who writes it to `work-session` and the agent file |
| `run-book-file.md`, the header's `output` line | `worker`, `log-put` |
| `readiness-file.md`, whole | cut: decision-24; the fields stand in `record-add` and `record-set`, and its tool line in `gather-tools` |

### `agents/work-coordinator.md`

| section | goes to |
| --- | --- |
| frontmatter; opener; Terms | stay, changed as 2.7 |
| The CLI: reading files | cut: data in; Starting names `plan read` and `record list` |
| The CLI: the exit-code guard | `calls`; the exit-4 arm cut: decision-26; the last arm to `refused/run_not_live` and the handling files of 2.2 |
| The CLI: the event table | `worker-spawn`, `worker-report`, `run-check`, `wave-end`; the `wave-start` row cut (CLI section 4); the question, answer, and note rows cut, since no command logs one (CLI section 4) |
| Starting | stays; the `run start` guard to `refused/run_not_startable` |
| Running a wave: steps, agent type, model and effort | stays |
| Running a wave: the prompt parts; the subplan prompt | `worker-prompt` |
| Running a wave: the spawn guard | `refused/paths_overlap` |
| While agents run | stays |
| Reports: the guard | stays |
| Reports: recording a landing and its guard | `unit-land`; `refused/commit_unknown`, `refused/not_on_trunk`, `refused/base_not_ancestor`; the message that asks a finished worker for its SHAs cut, since it resumes an ended agent |
| Reports: the wave's end | stays as one line; `refused/units_not_landed` |
| Asking: the guard, one question per message, the relay | stays, less the logging of each question and answer |
| Asking: writing into `plan.md`; the edit block | cut: decision-16 |
| Asking: the send guard | stays; "when your caller resumes you" cut: decision-6 |
| Finishing | stays, keyed on the plan's `finish` field; the `run finish` refusal to `refused/stories_unchecked` |
| The report | stays |
| Example | cut: plan, Decisions, "Coordinator" |

## 5. Three files drafted in full

### 5.1 A planning pass: `references/gather.md`

````markdown
# Gather

For every gather pass, optimize for records that hold everything a read can settle before the plan is written: each tool found, each unknown checked, each unit cut by topic, and each check the plan will name run once.

Entered: the size pass ends, or a later pass sends planning here.

## Steps

Act in this order. Each file a step names is in this directory; read it whole before you take that step.

1. Run `record list`. Where the repos size record answers `several`, read `gather-repositories.md`. Where the sessions size record answers `several`, read `gather-sessions.md`. Follow each through this pass.
2. Find the tools. Run `tools` once per repository the plan changes. Then read your own tool, skill, and agent lists for a tracker, a memory store, a skill that simplifies changed code, and a coordinator agent, which is one whose description claims running an approved plan. Add a tool record for each one found, with `record add`. Where a tool record has a job other than `asking`, read `gather-tools.md`.
3. Settle what is unchecked. For each must-verify record that reads open, run its check by `delegate-question.md`, then set the record to checked with what the check showed, with `record set`. For each assumed record, run the read that settles it by `delegate-question.md`, then drop the record with `record drop` and add the known record its result gives.
4. Cut the units. Read `gather-units.md` and take its steps.
5. With two or more unit records, run `waves`.
6. Run `status` and read `worked_by`. Take the value as it prints: `session` says the session that holds the approval works the plan, and `coordinator` says a coordinator runs the plan's workers. Where it reads `coordinator`, read `gather-workers.md`.
7. Add the isolation size record by the first arm that fits. A source names a mechanism where it says how this setup keeps two workers' changes apart.

   ```text
   isolation
     | waves answered a widest of 2 or more, and a tool record, a skill in
       your skill list, or the repository's own instructions names what
       gives workers here the isolation guarantee
         = answer: that mechanism, by the name its source gives it -> read
           gather-lanes.md
     | waves answered a widest of 2 or more
         = add a must-determine record that asks how this setup keeps two
           workers' changes apart, with waits between units until widest is
           1 as its other option -> leave this size record to the ask pass
     | otherwise
         = answer: one-at-a-time
   ```

8. Run each check the plan will name once, on the branch the work builds on, each by `delegate-question.md`. Add a known record with each result.

## Next

Take the first arm that fits.

```text
next
  | a unit record owns a path in a repository the repos size record leaves
    out
      = pass move to size
  | a known record added in this pass names an event outside the session
    that the work waits on, and the sessions size record answers one
      = pass move to size
  | otherwise
      = pass move to settle
```
````

What this draft shows for the other seven passes: a step names a command and never its fields; an add-on is named by its path at the step that tests its condition; the gate of the move to settle appears nowhere, since the script holds it and `refused/gate_unmet.md` holds what to do when it fails.

### 5.2 A command with a large JSON input: `references/record-add.md`

````markdown
# `record add`

For every `record add` call, optimize for one record that states one thing a later pass or an executor acts on, in the fields of its kind.

## Call

```bash
runbook record add --runbook [rb] <<'JSON'
[one object from the twelve below]
JSON
```

Send the object of the record's kind, with each bracket replaced by what it describes.

```json
{"kind": "intent",
 "text": "[what the work is, from the request's own account]"}

{"kind": "story",
 "text": "[As a (person and their role), (in the situation where the need arises), I want (what they do or see), so that (what it lets them do next).]",
 "done_when": "[an end state someone can observe, with the command, screen, or file that shows it]",
 "check": {"command": "[the command that shows done_when holds]",
           "result": "[its passing result]",
           "false_pass": "[each way the check could pass with the defect present, and what closes that]"}}

{"kind": "size",
 "question": "[repos | sessions | isolation]",
 "answer": "[for repos: one | several; for sessions: one | several; for isolation: one-at-a-time, or the mechanism's name]",
 "fact": "[the count, or the quoted words, that decided the answer]"}

{"kind": "tool",
 "job": "[asking for the asking tool; otherwise the job in a word or two, such as tracker or memory store]",
 "text": "[the tool by its exact name, and where you found it]"}

{"kind": "decision",
 "text": "[the settled choice]",
 "source": "[said | shown | inferred]",
 "where": "[where it was said or shown, as the message, the path and line, or the command; for inferred, what it was inferred from]",
 "status": "[open | confirmed; leave the field out for open]"}

{"kind": "known",
 "text": "[the fact]",
 "source": "[the path and line, the URL, or the command that showed it]",
 "read_on": "[the date it was read, as YYYY-MM-DD; leave the field out for today]"}

{"kind": "assumed",
 "text": "[what you hold without a source]",
 "evidence": "[what makes you hold it]"}

{"kind": "must-verify",
 "text": "[the fact still to be checked]",
 "check": "[the read or the command that settles it]"}

{"kind": "must-determine",
 "text": "[the choice only the user makes, with each option's tradeoff]"}

{"kind": "contract",
 "name": "[a short name; it becomes the record's id]",
 "status": "[fixed | open]",
 "boundary": "[what meets at this boundary: which code calls or reads which]",
 "declared_in": "[the file the declaration lives in]",
 "statement": "[the signature, the types, or the format, in full, as a consumer could paste it]",
 "language": "[the language of the statement, as a code block names it]",
 "data": "[what goes in and what comes out across the contract]",
 "open_detail": "[only for an open contract: what stays open, which unit closes it, and how that unit tells its consumers]",
 "relied_on_by": "[the callers, tests, or files that rely on it]",
 "change": "[stays | becomes]"}

{"kind": "unit",
 "name": "[a short name of letters, digits, dots, underscores, and hyphens; it becomes the record's id]",
 "changes": "[what the unit changes, in one sentence]",
 "owns": ["[each path the unit may change, as a path or as path#region]"],
 "parent": "[the name of the unit that holds this one; leave the field out for a unit no unit holds]",
 "provides": ["[each contract it implements, by name]"],
 "consumes": ["[each contract it builds against, by name]"],
 "waits": [{"unit": "[a unit it waits on]", "needs": "[the code it needs from that unit]"}],
 "makes_true": "[one sentence: what a person or a consuming unit observes once the unit lands]",
 "behaviors": ["[one behavior, with the command or the observation that shows it]"],
 "owes": "[each kind of output beyond the source: tests for each behavior, written and seen failing before the code that passes them; docs; a migration]",
 "known_in_advance": "[each fact planning found that reading the owned paths would miss, with its source; each skill to load before the first change, by exact name; or none]",
 "delegates": "[each part given to a delegate, with its steps]",
 "further": [{"label": "[two to four words naming a line made for this unit alone]", "text": "[that line: a procedure the worker follows that no other field holds]"}],
 "settle": "[the test cases, and everything inside the owned paths that no contract states; for a worker on haiku, numbered steps in place of these words, each with its path, its exact change, and its check]",
 "repository": "[the name of the repository it changes, as the plan's repositories field names it]",
 "edits": [{"path": "[a path, relative to the root]", "symbol": "[the exact symbol, or none]", "change": "[the change]"}],
 "test_first": "[the behavior the first failing test pins, and the reason it fails before the change]",
 "check": "[the command that runs only the tests this change adds or changes, its passing result, and the defect it catches]",
 "commit": "[the commit rule: through the repository's hooks, the message form, and what the hooks run]"}

{"kind": "side",
 "text": "[the work, and the paths it may change]"}
```

## Fill

- Send one record per call.
- Send at least `text` and `done_when` for a story, `name`, `status`, and `boundary` for a contract, and `name`, `changes`, and `owns` for a unit. Leave out every other field you do not hold yet, and add it with `record set`.
- Write a claim a source settles as a known record, and a claim you hold without one as an assumed record.
- Leave `provides`, `consumes`, `waits`, and `further` out of a unit that has none.
- Write each id you will cite later from the response, never from a guess at its number.

## Response

- `id` is the record's id. Use it in every `record set` and `record drop` call for this record.

## Refused

Each file below is in the directory this file is in.

- `id_taken` -> read `refused/id_taken.md`
- `record_missing` -> read `refused/record_missing.md`
- `size_exists` -> read `refused/size_exists.md`
````

What this draft shows for the other command references: the template is the file's body; a bracket carries the rule for its own value, so Fill holds only what no single bracket can; Refused gives each reason's file and nothing of the act. Which of a unit's fields a plan needs is the write pass's to say, and the script's to require. A unit named `palette` owning `src/meter/palette.ts` first goes in as `{"kind": "unit", "name": "palette", "changes": "Move the colour table into a module of its own.", "owns": ["src/meter/palette.ts"]}`.

### 5.3 The worker's file: `references/worker.md`

The coordinator's prompt gives the worker its name, the run book's path, the prefix, and this file's absolute path. This file is everything else a worker is told. It replaces the fixed lines of today's worker file and lane file.

````markdown
# Worker

For every unit you are started to work, optimize for one commit on the trunk that makes each of the unit's behaviors true, inside the paths you own, with notes the next agent on this work can carry on from.

`runbook` stands for the command prefix your prompt gives. `[your name]` and `[rb]` are the name and the run book path your prompt gives.

## Read your work

Run this first.

```bash
runbook worker read --runbook [rb] <<'JSON'
{"name": "[your name]"}
JSON
```

- `worker` is your own material: your checks, your commit rule, and the fields of your lane where it holds them.
- `holds` names the units you work, in order.
- `plan` holds the glossary, the constraints, and the conventions every worker follows.

Then run this once for each unit `holds` names, and work from what it returns.

```bash
runbook unit read --runbook [rb] <<'JSON'
{"unit": "[a unit's name, from holds]"}
JSON
```

- `unit` states what the unit changes, the paths it `owns`, what it `makes_true`, its `behaviors`, what it `owes`, what is `known_in_advance`, each line `further` adds for this unit alone, and what is yours to `settle`.
- `contracts` holds each contract the unit provides or consumes, stated in full.
- `context` names each file left for this unit's work.
- `notes` holds what an agent that worked this unit before you wrote. Where it holds entries, read them and carry on from the newest.

## Work

- Work in the directory your prompt names. Before your first change, note the commit your work starts from as your base SHA.
- Load each skill `worker.skills` and a unit's `known_in_advance` name, before the first change.
- Change only the paths your units own. A change you need outside them goes to the coordinator in a message, and you leave that file as it is.
- For each behavior, write its test and see it fail, then write the code that passes it.
- Meet each contract as `contracts` states it. A contract you find wrong goes in your report, and you leave it as stated.
- Decide what `settle` gives you without asking, and follow each line `further` holds.
- Run `worker.checks.command` until it gives `worker.checks.result`. Leave unrun the full suite, other workers' tests, and what `worker.hook_runs` names, which the commit runs.
- Send each command's output to a file under `/tmp`.
- Where `context` names a file, or a unit's lines name another unit's context file, read `context-read.md` in the directory this file is in, then the file. Where they name a planning document, read `document-read.md`, then the document. Where they name a researcher's answer, read `answer-read.md`, then the answer.
- Where `worker.delegates` or a unit's `delegates` names a delegate, you write its prompt, it works only on your paths, and it reports to you. Before you start it, read `choosing-models.md` in the directory this file is in, and pass the model and effort the delegate's entry names, or choose them by that page where it names none.

## Where your material holds `lane`

- The directory your prompt names is your workspace. Work nowhere else, and follow each rule of `worker.isolation_rules`.
- Where a new workspace lacks what your checks need, run `worker.provisioning` first.
- Where `worker.early_start` is set, write your failing tests against the fixed contracts as soon as the workspace exists. When the coordinator messages that a unit you wait on landed, run `worker.early_start.sync` before the rest.
- Run each check in the foreground, from the workspace.
- Keep each change a formatter or linter made, in whatever file, and commit it with yours.
- Leave to others a push, and every check or formatter run over files outside your paths.

## Commit and land

Once a unit's checks pass, commit that unit's change as one commit. Where your material holds `lane`, commit and land on the trunk by `worker.landing_steps`; otherwise commit by `worker.commit_rule`. Note the commit each unit's change became on the trunk as that unit's landed SHA. A command you cannot run goes to the coordinator, whole, in a message.

## Notes

After each commit, and after each decision a later agent on this unit would need, add a note to the unit.

```bash
runbook unit note --runbook [rb] <<'JSON'
{"unit": "[the unit's name]",
 "note": "[what changed, by path; each check you ran, with its result; each decision, with its reason; what remains]"}
JSON
```

## What you hand on, and what you keep

Where a unit owes a file another unit reads, such as a data file, read `context-put.md` in the directory this file is in and write the file by it, under your unit's name.

Where a command's output is worth keeping, such as the trace of a failure you report, read `log-put.md` in that directory and keep the output by it.

## Report

Send one final message to the coordinator, once your change has landed or a blocker stops you. End your turn only when no command you started still runs.

```text
landed <the landed SHA of the last unit you committed> <that commit's subject>
base <your base SHA>
unit <a unit's name> <its landed SHA>   (one line for each unit you worked)
branch <name>, then one of: rebase none | rebase clean | rebase resolved <files>   (only where the setup gave you a branch)
<what changed>
<what the next wave must know, or the word none>
```

Where a blocker stops you, the first line is `blocked: <your question>`, and the base line follows.

## A refused call

Where a call answers `"ok": false`, read the file `refused/<the reason it names>.md` in the directory this file is in, and do what it says.
````

A trial of this file and of `record-add.md` on the small tier, on an invented unit, produced valid calls with the right fields and the report line as written. It left two points to guess, both repaired above after the run: which directory a handling file is in, and which directory a worker without a lane works in. Both files have changed since that trial, with the layout by unit. A second trial ran `worker.md` as it stands above on the small tier, on paper, for an invented worker holding two units under one holding unit, with a note left on one unit, a context file to read, a data file owed, and a first `unit note` refused as `record_missing`. It produced `worker read`, one `unit read` per name in `holds`, a note per unit, the refused note sent again by `refused/record_missing.md`, `context read`, `context put` under its own unit, and a report with the base line and one `unit` line per unit. It followed `holds` over the worker's `units`, which named the holding unit. `record-add.md` with `parent` and `further` has not been run.

What a worker holds from this file: three commands written out, five more files named for the cases that need them, and one line for a refusal. It names no record command, no pass, no wave, and no command the coordinator runs. The work log is `unit note`, which every stage accepts (CLI 1.4), so a fresh agent on the unit reads the notes first and carries on (decision-6, decision-13).

## 6. For the user

The six choices this section held before are answered, and the design above carries each answer: a rendered file holds labels and data; one add-on per pass and topic; one handling file per reason; a contract that changes during a run stops the run for a reopen and a new approval; a session that works a plan itself records its run; a question asked during a run stays in the coordinator's report and in a unit's notes.

No choice is open. The eight choices of CLI section 7 are answered there, and this design is written with each answer. Two of them bear on a reference:

- A session that works a plan itself records no landing while its commit sits on a branch a person merges. It records the run and each check and finishes the run, and the unit reads as not landed in `status` from then on, since `unit land` is refused as `run_not_live` once the run reads done (`work-session` step 6; CLI 3.29).
- A worker's question spends none of its two starts. A worker that reports `blocked:` has ended, and its answer goes to a fresh agent under its name at the same attempt; only a start after a report of `failed` counts, so a worker may ask any number of questions (CLI 3.27; `refused/attempts_spent`).

`plan.md` stating top-level units alone (CLI section 7, item 5) changes no reference: no reference but `work-session` reads the rendered plan, and its plan has one unit.

## 7. Choices settled here, and where this document and the command-line design differ

### Settled, with the ground for each

- **A field's content rule lives in the bracket of the command that writes it.** The JSON's shape is the script designer's and what each field holds is this document's. One home per field follows: `record-add`, `plan-set`, `worker-set`, `handoff-write`. `record-set` points at `record-add.md` for a field's content and holds none of it.
- **Fixed template sentences become role references.** An agent that reads JSON never sees a layout's fixed words, so each sentence that instructs an executor moved to `worker`, `researcher`, `work-session`, `worker-prompt`, or the agent file. This revises the plan's "One home per rule" row that put the prompt form in the plan template.
- **Each reference names the next by a path inside one directory.** The entry file gives the directory once. A prompt for an agent without the skill gives the directory's absolute path. A handling file is named by the Refused line of the command reference, and for every reason by the rule in `calls.md`.
- **One handling file per reason, named for the reason.** `calls.md` and the role references send a reader to `refused/[the reason].md`, which finds a file only where every reason has one of its own. The reasons any command can return, and the six that `unit land` adds for a SHA, each have a file; where two act alike, one file says "As" the other in one line.
- **Step files stay, beside the command references.** "One prompt per command" (decision-27) fixes a file per command. It leaves the judgment between calls without a home, so each pass and each called procedure keeps a file of its own, which names commands and holds none of their fields. The plan's `pass-` and `loop-` prefixes go, since a pass's reference is named for the pass and `pass-move` is a command's.
- **Move choice lives in each pass's Next guard, and nowhere else.** Decision-27 replaces the half of decision-8 that had the script print the next move, and CLI 3.5 states the script holds no order. Gates stay the script's, and no reference states one.
- **A command reference holds no "when".** The step that calls a command says when. This keeps a pass's rules out of the command files.
- **A worker reads one file to start.** Its three standing calls are written out in `worker.md`, so it reads a command reference only for a call the work needs, and a handling file only when a call is refused.
- **A planner's delegate is stored nowhere.** `delegate-question` and `worker-set` each say so for their own reader. What a delegate produces goes in as a planning document, or as a context file of the unit it bears on. A delegate that cuts a unit into units adds those records itself, by `delegate-unit`, and has no pass and no stage of its own (CLI 3.17).
- **Checks the script makes left the verify add-ons.** The sixteen codes of `validate` and the four waves codes (CLI 3.8, 3.15) cover what several of today's Verify bullets test by hand; each such bullet is cut under decision-10 and the rest stay.
- **No file has an agent resumed.** A message to an agent that has sent its final report resumes it, so no file sends one. The places this changed: the entry file's standing line on planning that stopped; `delegate-unit` and `delegate-mission`, which start a fresh delegate; `advise`, which starts a fresh coordinator with the answers; the agent file's Reports, Asking, and send guard; `worker-prompt`, whose replacement rule covers a blocked worker and a failed one; `unit-land` and the three handling files for a refused SHA, which go to the caller; `refused/run_not_startable`; and the unit's notes, which a fresh agent reads first.
- **A contract that changes during a run stops the run.** The advisor has the run stopped and reads `sort-request`, which reopens the plan for the change and a new approval. The coordinator's side stands in the agent file's Asking: stop the workers the contract binds, let the others land, `run stop`, and return.
- **A session that works a plan itself records its run** with `run start`, `run check`, `wave end` for wave 1, and `run finish` (CLI 3.24). It is stored as no worker and works from the rendered `plan.md` (CLI 1.5).
- **The advisor writes the note for an answer that binds a unit's work**, with `unit note`. The coordinator stores nothing but what the run commands record, and a fresh worker on the unit finds the answer through `unit read`.
- **A worker's report names each unit it worked**, as one `unit <name> <SHA>` line, since a landing is recorded per unit (CLI 3.29) and a worker may hold several. `worker.md` has it commit each unit alone.
- **A worker may hold units of two or more waves only where the later ones wait on no other worker's unit.** A worker reports once, after its last unit, and `wave end` asks a landing of every unit of the waves so far (CLI 3.24). `write-workers` holds the rule for the planner, `validate` checks it as `worker_waits_on_other` (CLI 3.8), and `refused/validation_problems` holds the repair.
- **`open` takes its two harness values from the entry file.** The entry file is the one file the harness fills such strings in, so it holds both for `open.md` to copy [?].
- **The ask pass gains one step**, adding the isolation size record from the user's answer. Today's gather guard leaves that record "to the ask pass" and no step there writes it [?].
- **Earlier run books are an optional example.** `write-plan` holds the one line that allows reading an earlier run book, in place of the two example plans the restructure deletes.

### Names shared with the command-line design

A script compared the two files as they stand. Each of the 39 commands of CLI section 2 has one row in section 1.2 and one outline in section 2.1, under a file name that is the command's words joined by hyphens. Each of the 60 reasons the command-line design returns has one row in section 1.3 and one in section 2.2. Each of the 149 JSON keys in this document's templates stands in the command-line design as a field name. The sixteen `code` values of CLI 3.8 and the eleven names `unmet` can hold (CLI 3.5) each have an arm in `refused/validation_problems` and `refused/gate_unmet`.

Three further points stand there too: `status` lists each worker with `agent_type`, `model`, and `effort` (CLI 3.4), so `worker-prompt` takes them from there; `unit note` is accepted in every stage from any caller (CLI 1.4); and the rendered plan's Run line is one sentence for every plan, whatever `worked_by` reads: "Run: read `[the absolute path of the skill's references directory]/hand-over.md` and follow it before any edit." (CLI 9.2). `hand-over` then routes on `worked_by`.

### Gaps closed between the two documents

- **A worker's units across waves.** The command-line design gained the `validate` code `worker_waits_on_other`, with `worker`, `unit`, and `waits_on` (CLI 3.8).
- **The copy `publish` falls back on.** CLI 1.5 now names it as the second read of rendered Markdown: the agent that publishes may copy the bytes of `plan.md` to the plan-mode file with its own file tool.
- **The Run line's words.** CLI 9.2 now states the sentence above.
- **A session's landing on a branch, and a question as an attempt.** CLI section 7 answers both, as items 6 and 7: a session records no landing on a branch (CLI 3.29), and only a start after a report of `failed` counts (CLI 3.27). Section 6 here names the references each answer bears on.

### The move out of the exit pass

- The exit pass has one legal move backward, to settle, ungated (CLI 3.5). `refused/open_records` takes it. `refused/no_unit` takes gather where that move is legal and align otherwise, since settle reaches gather only while a must-verify record is open (CLI 3.5).

### Lines made for one unit alone

The unit record's optional field `further` holds each line made for one unit alone, as a list of `{"label", "text"}` entries (CLI 3.11). `write-plan` sends such content there, `record-add` carries its bracket, and `worker.md` and `work-session` tell their readers to follow it. `known_in_advance` and `settle` keep their own meaning.
