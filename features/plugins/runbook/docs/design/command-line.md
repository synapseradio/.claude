# The `runbook` command line, redesigned

The script gates moves and stores the run book as JSON, from which it renders every Markdown file. It decides the path of every file a run book holds. It prints one small JSON object per call and no instruction. Every call that carries data takes one JSON object. What an agent does with a response is written in the skill's references, the instruction files an agent reads, whose design is `features/plugins/runbook/docs/design/references.md`, cited by section. This document is the home of each command's name, input, response, and refusal reasons, and of the run book's layout.

Sources: the specification `~/.scratchpad/-claude/runbook-improvements/runbook-formal-specification__11-46AM_19-12-2026.md` (cited as "spec" with a row id or gap id), today's script under `~/.claude/features/plugins/runbook/skills/runbook/scripts/` (cited as `cli/FILE:LINE`), and the six templates under `~/.claude/features/plugins/runbook/skills/runbook/assets/` (cited as `assets/FILE:LINE`). A clause ending `[?]` is a prediction no run has shown. A clause ending `[.?]` repeats a statement that reached this design without a source.

## 0. The problem, and what would show it is the wrong one

A person reads agent calls to `runbook` and cannot read them: one record is one call of up to eighteen conditional flags with quoted prose (`cli/lines.py:256-282`), and one log event is one of eight kinds spread over fourteen flags (`cli/run.py:486-503`). Responses carry advice the agent already holds: gates, judge items, a suggested move, and whole reference files (`cli/passes.py:278-312`).

The problem is stated as "the call shape hides the data, and the script speaks instructions". It is the wrong problem if a transcript of one planning session shows the unreadable part sits elsewhere, such as in the uv prefix or in the run book's path. The cheap test: take one recorded session, rewrite ten of its calls in the shape of section 2, and ask the person which they can read.

A second observation stands beside the first. Today the caller chooses each file's path: `put --file` takes a path relative to the run book (`cli/files.py:170-174`), and `file new --name` takes a file name (`cli/files.py:374`). A run book filled under today's script holds one file per worker at its top level, and one `artifacts/` directory in which the records view, design notes, workers' data files, and scripts sit side by side.

That problem is stated as "the caller chooses each path, so two callers lay one run book out two ways". It is the wrong problem if run books filled by different agents already agree on the directory each kind of file sits in. The cheap test: list the trees of two filled run books and compare where each kind of file landed.

A third observation concerns what a file is filed under. A unit outlives the agent that works it: a blocked or failed worker is replaced by a fresh agent, and a reopened plan may give the unit to another worker. A part of a plan that gets a plan of its own sits today in a second run book, with a stage, a hand-off, and a run of its own.

That problem is stated as "work is filed by who did it and planned in more than one place, so the next agent on a unit needs the last agent's name, and a part's plan is approved somewhere other than the plan it is part of". It is the wrong problem if a unit is in practice worked by one agent from its start to its landing and no plan is cut into parts that are planned apart. The cheap test: in the coordinator's logs of recorded runs, count the units with spawn events under two agent ids, and count the run books that hold a nested one.

## 1. Rules every command follows

`runbook` stands for `uv run --python 3.15 --no-project [path]/runbook.py`.

### 1.1 The call

```text
runbook COMMAND [--runbook DIR] [--from FILE]
```

- An address is an argument. `--runbook DIR` names the run book, and every command takes it except `open`.
- Data is JSON. A command that carries data reads exactly one JSON object from standard input, encoded as UTF-8. A command that carries none never reads standard input. No command has optional data.
- `--from FILE` is accepted by every data-carrying command. The file holds exactly what standard input would hold, and standard input is then left unread.
- Every field name is written as this document writes it. A field the command does not list is refused. No field has a short form.
- No field names a path inside the run book. Where a command creates or reads a file there, the caller gives names and the script derives the path (section 1.6). The fields that hold a path each name something outside the run book: `directory`, `home_template`, `plugin_data`, `plan_mode_file`, `path`, and `source`.
- `--help` after any command prints its usage line and its field names.

The agent passes the object through a heredoc with a quoted delimiter, so the shell changes no character:

```bash
runbook record add --runbook [rb] <<'JSON'
{"kind": "story", "text": "A reader sees the meter in their terminal's own colours.", "done_when": "bun test src/meter/palette.test.ts passes"}
JSON
```

### 1.2 The response

Every response is one JSON object on the first line of standard output. Standard error stays empty.

| outcome | first line | exit code |
| --- | --- | --- |
| done | `{"ok": true, ...}` with the fields section 2 lists | 0 |
| the run book's state says no | `{"ok": false, "reason": "...", ...}` | 1 |
| the call is malformed, whatever the state | `{"ok": false, "reason": "...", ...}` | 2 |
| a path or the state file cannot be read or written | `{"ok": false, "reason": "...", ...}` | 3 |

- `reason` is one lowercase name with underscores, from the lists in this document. A refusal carries beside it only the fields its row names, which identify what the reason is about: a record id, a path, a status.
- No response holds a sentence, a command to run, or a reference's name. Every failure is a name: a `reason`, and inside `validation_problems` and `waves_problems` one `code` per defect. The only free text a response returns is text the caller stored: a record's field, a file's content, a worker's question.
- A refused command changes nothing.
- Three commands print more than the first line: `document read`, `context read`, and `answer read` each print a blank line and then the file's text.
- A response that names a file in the run book gives its absolute path in `file`, as section 1.6 derives it.

### 1.3 Reasons any command can return

| reason | exit | fields beside it | returned when |
| --- | --- | --- | --- |
| `command_unknown` | 2 | none | the command name is not in section 2 |
| `argument_missing` | 2 | `argument` | `--runbook` is absent |
| `input_missing` | 2 | none | a data-carrying command received an empty input |
| `input_not_json` | 2 | none | the input does not parse as JSON |
| `input_not_object` | 2 | none | the input is JSON other than one object, or text follows the object |
| `field_missing` | 2 | `field` | a required field is absent |
| `field_unknown` | 2 | `field` | the object holds a field the command, or the record's kind, does not list |
| `field_invalid` | 2 | `field` | a field's type or value is outside what its row allows |
| `runbook_missing` | 3 | `path` | `--runbook` names no directory |
| `state_missing` | 3 | `path` | the directory holds no readable `state.json`, or one of a newer schema |
| `path_unreadable` | 3 | `path` | a file the command reads cannot be read |
| `path_unwritable` | 3 | `path` | a file the command writes cannot be written |
| `lock_busy` | 3 | none | the state lock was not taken in 10 seconds (`cli/state.py:29`) |

`field` names a nested field by a dotted path, such as `waits.0.unit` or `known.source`.

Section 2 lists, per command, only the reasons beyond these.

### 1.4 Stages and what each closes

A run book's stage is `planning`, `published`, or `approved` (spec 2.2). The stage `approved` is **closed**: the plan's data is what somebody approved.

| write | planning | published | approved |
| --- | --- | --- | --- |
| `record add`, `record set`, `record drop`, `tools` | accepted | accepted | `stage_closed` |
| `plan set`, `worker set`, `worker drop` | accepted | accepted | `stage_closed` |
| `document put` | accepted | accepted | `stage_closed` |
| `context put`, `answer put`, `log put`, `unit note`, `handoff write` | accepted | accepted | accepted |
| `wait set`, `wait clear` | accepted | `not_planning` | `not_planning` |
| `pass move` | by its gate | to `align` or `settle` | `stage_closed` |

`stage_closed` carries `stage`. `not_planning` carries `stage`. Both exit 1. The one command that leaves the closed stage is `reopen`.

One run book holds every unit of the plan at every depth (section 3.2), so the stage is one value, and one `publish` and one `approve` cover the whole plan: `plan.md` states the top-level units, and the `unit.md` of each unit that holds units states the units it holds (sections 3.9 and 9.2).

A contract or any other record that must change during a run has one path: `run stop`, then `reopen`, the change, and a new `publish` and `approve`. `reopen` is refused while the run reads running or finishing (section 3.7), and no command changes a record in the closed stage.

The script identifies no caller. A command a stage accepts is accepted from any agent that holds the run book's path.

### 1.5 Data in, Markdown out

The state file holds every part of a run book as JSON: the records, the plan's fields, each worker, each unit's notes and landing, the handoff notes, the run's events, and the name and owner of every free file. The script renders `plan.md`, the records view, each unit's file and notes, each researcher's question file, each handoff note, and the coordinator's log from that JSON after every write, in the layout of the templates under `skills/runbook/assets/` and at the paths of section 1.6. An agent supplies and reads the data and never the Markdown, with two exceptions, both for `plan.md` at the path `status` gives as `plan`. The session that works a plan itself reads it. The agent that publishes may copy its bytes to the plan-mode file with its own file tool, where the harness lets only that agent write the file; `publish` then finds the bytes there and writes none (section 3.9). The rendered files are otherwise for a person, for the plan-mode file, and for a path handed to a tool that takes one. No command accepts a write to a rendered file, and no command returns one.

Each template bracket is filled from one stored field, or computed. Section 9 maps every bracket of the six templates to its field or its computed value. The script computes:

- the Run line, with the absolute path of the skill's `references/` directory in it, and the Shape line
- the Glossary's lines for the run book, for `runbook`, for the coordinator's log, and for the advisor
- the root and the trunk from the recorded repository, and the trunk commit at planning from the `base_sha` stored when the repository was recorded (`cli/state.py:362`)
- Target outcomes from the story records, Decisions from the decision records, and the Module map and Contracts from the unit and contract records
- the Roster and each Work entry from the workers and units, and each wave's members from the stored order
- every part's presence, from the condition its template states
- every file path, and each date a write happened on

The run's events are `run-start`, `spawn`, `report`, `landed`, `wave-end`, `check`, `run-finish`, and `run-stop`, every event a command of the run writes. Each is appended by the one command section 3 names for it, and the coordinator's log is rendered from them. No planning command appends an event (G37).

Planning progress is stored as the stage, the pass, the one wait, and the records, and as nothing more. No field records a loop an agent is inside, the step it reached in a pass, a settled judge item, a spawn not yet recorded, or what a request said; an agent that loses its context finds those only where it wrote them as records, documents, or notes (G1, G19, G31, accepted as they stand). No command appends a question, an answer, or a note to the log. `worker report` stores a blocked worker's question, and the script stores no answer beside it: a question asked during a run is kept in the coordinator's final report and, where it binds a unit's work, in a `unit note`.

Four kinds of file are **free**: the script stores the bytes it is given and renders nothing into them.

| kind | what it is | written by | read by |
| --- | --- | --- | --- |
| document | text planning produces and keeps about the plan as a whole: a design note, the alignment, what a planning delegate returned | `document put` | `document read` |
| context | a file that bears on one unit's work and is handed on: what a planner prepared for the unit ahead of the run, and what the unit's agent produced that another unit reads | `context put` | `context read` |
| answer | a researcher's answer to its question | `answer put` | `answer read` |
| log | raw output of a run: a command's output, a trace | `log put` | the path in `file` |

The command's noun is the file's kind. A caller picks the kind by picking the command, and gives the file's name and, for a context file or a unit's log, the unit's name. An answer has no name to give: each researcher has one.

### 1.6 The layout

This tree is the one statement of where a run book's files sit. Every other section cites it.

```text
[plan].runbook/
├── state.json                  the stored JSON                    every command that changes anything
├── .state.lock                 the lock a write holds
├── plan.md                     rendered: the plan                 from `open` on
├── plan-documents/
│   ├── readiness.md            rendered: the records              from `open` on
│   └── [name]                  free: a document                   `document put`
├── units/
│   └── [unit]/
│       ├── unit.md             rendered: the unit's file          `record add` of kind `unit`
│       ├── notes.md            rendered: the unit's notes         `unit note`
│       ├── context/
│       │   └── [name]          free: a context file               `context put`
│       ├── logs/
│       │   └── [name]          free: a unit's log                 `log put` with `unit`
│       └── units/
│           └── [unit]/         a unit this unit holds, same layout   `record add` of kind `unit` with `parent`
├── questions/
│   └── [researcher]/
│       ├── question.md         rendered: the researcher's question   `worker set` with role `researcher`
│       └── answer.md           free: the researcher's answer      `answer put`
├── handoffs/
│   └── [session].md            rendered: one handoff note         `handoff write`
└── logs/
    ├── coordinator-log.md      rendered: the run's events         from `open` on
    └── [name]                  free: a log of the run             `log put` without `unit`
```

The right-hand column names the command whose call first creates the file. `[plan]` is `name` of `open`, and the run book's own directory is where `home_template` resolves (section 3.1). `[unit]` is `name` of a `record add` of kind `unit`. `[researcher]` is `name` of a `worker set` whose role is `researcher`. `[session]` is `session` of `handoff write`. `[name]` is `name` of the put command on its row.

- **Names.** `[plan]` matches `[a-z0-9][a-z0-9-]*`. `[unit]`, `[researcher]`, `[session]`, and `[name]` match `[A-Za-z0-9][A-Za-z0-9._-]*`, so none holds a slash and none is `.` or `..`. A name outside its pattern is `field_invalid` and creates nothing.
- **A unit's directory.** A unit whose record has no `parent` sits at `units/[unit]/`. A unit whose `parent` names another unit sits at `units/[unit]/` inside that unit's directory. A unit `swatch` whose `parent` is `palette`, whose own `parent` is `meter-colours`, sits at `units/meter-colours/units/palette/units/swatch/`. The same five entries, `unit.md`, `notes.md`, `context/`, `logs/`, and `units/`, sit in a unit's directory at every depth. A caller names the unit by its bare name at every depth (section 3.2), and the script follows `parent` to the directory.
- **Reserved names.** `document put` refuses the name `readiness.md`, and `log put` without `unit` refuses the name `coordinator-log.md`, each as `field_invalid`. No unit name is reserved: a held unit sits under `units/`, so it meets none of the five entries.
- **Directories.** A directory exists exactly when it holds a file. The script creates it with the first file written into it and removes it with the last. `open` writes `state.json`, `plan.md`, `plan-documents/readiness.md`, and `logs/coordinator-log.md`, so those two directories exist from then on. A unit's directory exists from the `record add` that creates the unit, which renders its `unit.md`, until the `record drop` that removes it.
- **Who has a directory.** Every unit record, at every depth, whoever works it: a worker, a lane, or the session that works the plan itself. Every worker of role `researcher`, under `questions/`. A worker of role `worker` or `integrator` has none: it is an assignment, and its fields are rendered into the `unit.md` of each unit it holds (section 3.17). A planning delegate has none; what it returns that is kept is a document, or a context file of the unit it bears on.
- **Whose logs sit where.** Raw output of work on one unit sits in that unit's `logs/`, whoever produced it. Raw output that belongs to no one unit sits in the top-level `logs/`: the coordinator's, a researcher's, a run of the whole suite.
- **Moving.** A `record set` that changes a unit's `parent` moves that unit's directory, with everything inside it, to where the rule above places it. No other call moves a file.
- **Nothing else.** The script writes no other file in a run book and reads none. A file some other hand placed there appears in no response.

The same sequence of calls against two empty run books yields the same tree, since each path is a function of the names and the `parent` values in the calls and of nothing else.

## 2. Command table

| command | what it does | machine | data |
| --- | --- | --- | --- |
| `open` | Creates a run book at the path its home template resolves to. | planning | yes |
| `status` | Prints the stage, pass, wait, who works the plan, the run, the units, the workers, the questions, and the names of the free files. | planning | no |
| `pass move` | Moves planning to another pass behind that move's gate. | planning | yes |
| `wait set` | Stores what planning waits on, replacing the wait stored before. | planning | yes |
| `wait clear` | Stores that planning waits on nothing. | planning | no |
| `reopen` | Returns an approved run book to planning at the settle pass. | planning | no |
| `validate` | Checks that the stored data fills every part the plan's form requires and that its parts agree. | planning | no |
| `publish` | Copies the rendered `plan.md` to the plan-mode file and records the plan as published. | planning | yes |
| `approve` | Records the published plan as approved and opens its run. | planning | no |
| `record add` | Adds one record. A unit record may name the unit that holds it. | records | yes |
| `record set` | Changes one record's fields, its status, or both. | records | yes |
| `record drop` | Removes one record. | records | yes |
| `record list` | Prints every record. | records | no |
| `tools` | Records a repository and one tool record per tool it offers. | records | yes |
| `waves` | Orders the leaf units into waves and stores the order. | records | no |
| `plan set` | Stores fields of the plan, from which `plan.md` is rendered. | files | yes |
| `plan read` | Prints the plan's stored fields. | files | no |
| `worker set` | Stores one worker: a Roster row, and either an assignment to units or a researcher's question. | files | yes |
| `worker drop` | Removes one worker. | files | yes |
| `worker read` | Prints one worker's stored fields and the names of the leaf units it holds. | files | yes |
| `unit read` | Prints one unit's record with the worker that holds it, its contracts, its notes, the plan parts it relies on, and the names of its context files and logs. | files | yes |
| `unit note` | Appends one note to a unit's notes. | files | yes |
| `document put` | Writes one document into `plan-documents/`. | files | yes |
| `document read` | Prints one document. | files | yes |
| `context put` | Writes one context file into a unit's `context/`. | files | yes |
| `context read` | Prints one context file of a unit. | files | yes |
| `answer put` | Writes a researcher's answer. | files | yes |
| `answer read` | Prints a researcher's answer. | files | yes |
| `log put` | Copies one file of raw output into a unit's `logs/`, or into the top-level `logs/`. | files | yes |
| `handoff write` | Stores one session's handoff note. | files | yes |
| `handoff read` | Prints one session's handoff note. | files | yes |
| `run start` | Opens wave 1 of an approved plan. | run | no |
| `run check` | Logs one check's command and result, for a story or for the whole. | run | yes |
| `wave end` | Closes the run's current wave and opens the next, or moves the run to finishing. | run | yes |
| `run finish` | Closes a finishing run once every story has a passing check. | run | no |
| `run stop` | Stops the run. | run | yes |
| `worker spawn` | Records that a worker was started. | run | yes |
| `worker report` | Records a worker's report by its first line. | run | yes |
| `unit land` | Records a leaf unit's commit on the trunk. | run | yes |

Two keys run through the table. What an agent leaves behind is keyed by the unit: its notes, its context files, its logs, and its landing, so a fresh agent on the unit finds them through the unit's name. What concerns one running agent is keyed by the worker: its stored assignment, its spawn, its report, and the overlap check at its spawn.

A unit is named by the field `unit` in every command that takes one. A worker is named by `name` in `worker set`, `worker drop`, and `worker read`, where the name is the stored object's own field, and by `worker` in every other command.

## 3. Each command

Field tables read: name, type, whether required, allowed values. "string" means a non-empty string. Each "refused" table lists reasons in the order the command tests them; the first that fits is returned. Reasons of section 1.3 and the `stage_closed` and `not_planning` rows of section 1.4 apply as well and come first.

### 3.1 `open`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `name` | string | yes | matches `[a-z0-9][a-z0-9-]*` |
| `directory` | string | yes | an existing directory; its git repository, where it has one, is recorded as the plan's first repository |
| `home_template` | string | no | a path template over the tokens `{data}`, `{home}`, `{project}`, `{branch}`, `{repo}`, `{plan}`. Absent, empty, or holding the unfilled text `${user_config.`, it is `{data}/runbooks/{project}/{plan}.runbook` (`cli/state.py:43`, `:419-444`) |
| `plugin_data` | string | where the template uses `{data}` | a directory path; the unfilled text `${CLAUDE_PLUGIN_DATA}` is `field_invalid` |

The template resolves as today (`cli/state.py:392-444`): `{plan}` is `name`, a leading `~` is the home directory, a path segment whose tokens all resolve to nothing is left out, and the result must be absolute.

```bash
runbook open <<'JSON'
{"name": "usage-meter", "directory": "/work/term-app", "home_template": "~/plans/{project}/{plan}.runbook"}
JSON
```

Success, exit 0: `{"ok": true, "runbook": "/home/dev/plans/term-app/usage-meter.runbook", "created": true}`. The new run book stands at stage planning, pass align, waiting on nothing, run not_approved. Where the run book already has a state file, nothing changes and `created` is false.

Refused: only the reasons of section 1.3. An unknown token, a `{repo}` token outside a git repository, and a result that is not absolute are `field_invalid` with `field` `home_template`.

### 3.2 How a command names a unit

Units nest. A unit record may name, in `parent`, the unit that holds it, and a held unit may hold units of its own, to any depth. This section is the one statement of the nesting rules, and every command that takes a unit follows it.

- **One name.** A unit's name is its record id, unique among all the run book's records whatever its depth (`id_taken`, section 3.11). Every field that names a unit takes that bare name: `parent`, `waits[].unit`, a worker's `units` and `consumed_by`, a session's `units`, and the field `unit` of `unit read`, `unit note`, `context put`, `context read`, `log put`, and `unit land`. No field takes a path, and none takes a name qualified by its ancestors. A name that matches no unit record is `record_missing` with `id`.
- **Terms.** A unit *holds* each unit whose `parent` names it. A unit is *under* another where a chain of `parent` values leads from it to the other. A *leaf* is a unit that holds no unit. A unit's *ancestors* are the units it is under, outermost first.
- **The directory.** Section 1.6 derives it from the chain of `parent` values.
- **What a leaf does.** A leaf is one change that makes one commit and passes its checks alone. `waves` orders leaves, `plan.waves` and the run count waves of leaves, and `unit land` records a landing on a leaf.
- **What a unit that holds units does.** It makes no commit of its own: its change is the changes of the leaves under it. It has a `unit.md`, notes, `context/`, and `logs/` like any unit, and it is never a member of a wave.
- **Holding through a list.** A list of unit names, a worker's `units` or a session's `units`, holds each unit it names and every unit under it. The worker that holds a leaf is the one whose `units` names the leaf or one of its ancestors.
- **Waits.** A `waits` entry stored on a unit binds every leaf under it. An entry that names a unit which holds units waits on every leaf under that unit (section 3.15).
- **Owned paths.** Each `owns` entry of a held unit lies inside its parent's `owns`: the parent's list holds the same path, either whole or with the same region. A parent's `src/meter/render.tsx` covers a held unit's `src/meter/render.tsx#colours`; a parent's `src/meter/render.tsx#colours` covers that same entry and no other region. `validate` reports each entry outside as `owns_outside_parent` (section 3.8).
- **Contracts.** A contract is one record whatever the depth of the units that provide or consume it. `waves` and the Module map read `provides` and `consumes` from leaves alone. On a unit that holds units, the two fields are rendered in its `unit.md` and its Work entry, and `waves` checks only that each names a contract record.
- **Required fields.** Each "`validate` requires" of section 3.11 for `makes_true` applies to every unit. Each one for `behaviors`, `owes`, `settle`, `known_in_advance`, `repository`, `edits`, `test_first`, unit `check`, and `commit` applies to leaves alone.
- **One planning, one approval, one run.** Units at every depth are records of one run book. The script stores nothing about who cut a unit into units: the planner, or a planning delegate it starts, adds them with `record add`. `publish` and `approve` cover every unit, `waves` puts every leaf into one order, and one run counts one sequence of waves.

```bash
runbook record add --runbook [rb] <<'JSON'
{"kind": "unit",
 "name": "palette",
 "parent": "meter-colours",
 "changes": "Move the colour table out of the render file into a module of its own.",
 "owns": ["src/meter/palette.ts", "src/meter/render.tsx#colours"]}
JSON
```

Success, exit 0: `{"ok": true, "id": "palette"}`. The unit's file is `[rb]/units/meter-colours/units/palette/unit.md`, and every later call names the unit as `palette`.

### 3.3 `unit read` and `unit note`

`unit read` takes `{"unit": string}` and returns everything that unit's file holds, exit 0:

```json
{"ok": true,
 "unit": {"kind": "unit", "id": "palette", "parent": "meter-colours", "...": "every field of the record"},
 "ancestors": ["meter-colours"],
 "units": [],
 "worker": {"name": "palette-worker", "role": "worker", "...": "every stored field"},
 "contracts": [{"kind": "contract", "id": "palette-api", "...": "every field of the record"}],
 "plan": {"glossary": [], "constraints": "...", "conventions": []},
 "notes": [{"at": "2026-12-19T14:02:11+00:00", "note": "The fallback table keeps bright black."}],
 "context": ["fallback-table.tsv"], "logs": [],
 "landing": null,
 "runbook": "[rb]", "file": "[rb]/units/meter-colours/units/palette/unit.md"}
```

| field | type | values |
| --- | --- | --- |
| `unit` | object | the unit's record, every stored field |
| `ancestors` | array of strings | the names of the units it is under, outermost first |
| `units` | array of strings | the names of the units it holds, in the order added |
| `worker` | object or null | the stored worker that holds it (section 3.2); null where none does |
| `contracts` | array of objects | the records of the contracts it provides or consumes |
| `plan` | object | the plan's `glossary`, `constraints`, and `conventions` |
| `notes` | array of objects | each `{"at", "note"}`, oldest first |
| `context`, `logs` | arrays of strings | the names stored in this unit's `context/` and `logs/` |
| `landing` | object or null | the landing `unit land` stored (section 3.29) |
| `file` | string | the path of its `unit.md` |

The response holds nothing of the units it holds beyond their names, and nothing of its ancestors beyond theirs; a reader that wants one of them reads it by name. Refused: `record_missing`, exit 1, with `id`, where `unit` names no unit record.

`unit note` takes `{"unit": string, "note": string}` and appends the note, with the time, to that unit's notes, from which its `notes.md` is rendered. Success, exit 0: `{"ok": true}`. Every stage accepts it, from any caller, for a unit at any depth. Refused: `record_missing`, exit 1, with `id`.

```bash
runbook unit note --runbook [rb] <<'JSON'
{"unit": "palette", "note": "The fallback table keeps bright black; legend reads it as index 8."}
JSON
```

Notes belong to the unit and to no agent. An agent that takes over a unit, under the same Roster name or another, reads them with `unit read` and needs no earlier agent's name.

### 3.4 `status`

No data. Success, exit 0, whenever the state file is readable:

```json
{"ok": true,
 "runbook": "/home/dev/plans/term-app/usage-meter.runbook",
 "stage": "planning",
 "pass": "gather",
 "wait": {"on": "delegate", "note": "cuts meter-colours into units"},
 "worked_by": "coordinator",
 "form": "brief",
 "plan": "/home/dev/plans/term-app/usage-meter.runbook/plan.md",
 "published": null,
 "run": {"state": "not_approved"},
 "units": [{"name": "meter-colours", "parent": null, "units": ["palette"], "worker": null, "file": "/home/dev/plans/term-app/usage-meter.runbook/units/meter-colours/unit.md", "context": [], "logs": [], "landed": false},
           {"name": "palette", "parent": "meter-colours", "units": [], "worker": "palette-worker", "file": "/home/dev/plans/term-app/usage-meter.runbook/units/meter-colours/units/palette/unit.md", "context": ["fallback-table.tsv"], "logs": [], "landed": false}],
 "workers": [{"name": "palette-worker", "role": "worker", "agent_type": "general-purpose", "model": "sonnet", "effort": "medium", "units": ["palette"]}],
 "questions": [],
 "documents": [{"name": "alignment.md", "file": "/home/dev/plans/term-app/usage-meter.runbook/plan-documents/alignment.md"}],
 "handoffs": [],
 "logs": [],
 "open": {"must_verify": ["must-verify-1"], "must_determine": []}}
```

| field | type | values |
| --- | --- | --- |
| `stage` | string | `planning`, `published`, `approved` |
| `pass` | string or null | `align`, `size`, `gather`, `settle`, `ask`, `write`, `verify`, `exit`; null outside stage planning |
| `wait` | object or null | a stored wait (section 3.6); null outside stage planning |
| `worked_by` | string | `undecided`, `session`, `coordinator` (spec Terms) |
| `form` | string | `lean`, `brief` |
| `plan` | string | the path of the rendered `plan.md` |
| `published` | object or null | in stage published: `{"plan_mode_file": path, "current": bool}`; `current` is true where `plan.md` and the plan-mode file both hash to the published `sha256` and the held units' files hash to the published `held_sha256` (section 3.9) |
| `run` | object | `state` is `not_approved`, `not_started`, `running`, `finishing`, `done`, or `stopped`; while running also `wave` and `workers`; once stopped also `why` |
| `run.workers[]` | objects | `worker`, `agent_type`, `agent_id`, `attempt` (1 or 2), `status` (`running`, `blocked`, `failed`, `answered`, `landed`), and `question` or `reason` where stored |
| `units[]` | objects | one per unit record at every depth, in the order added: `name`, `parent` (a unit's name, or null), `units` (the names it holds), `worker` (the name of the worker that holds it, or null), `file` (the path of its `unit.md`), `context` and `logs` (the names stored for it), `landed` (whether it has a landing) |
| `workers[]` | objects | `name`, `role`, `agent_type`, `model`, `effort`, and `units` as stored; `units` is empty for a researcher |
| `questions[]` | objects | one per researcher: `worker`, `file` (the path of its `question.md`), `answer` (the path of its `answer.md`, or null where none is stored) |
| `documents[]` | objects | `name`, `file`: each document `document put` stored |
| `handoffs[]` | objects | `session`, `file`: each handoff note `handoff write` stored |
| `logs` | array of strings | the name of each log stored in the top-level `logs/` |
| `open` | object | `must_verify` and `must_determine`, each the list of ids of the records of that kind that read open |

The rendered files `plan-documents/readiness.md`, `logs/coordinator-log.md`, and each unit's `notes.md` are listed nowhere; section 1.6 gives their paths.

Refused: only the reasons of section 1.3.

### 3.5 `pass move`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `to` | string | yes | `align`, `size`, `gather`, `settle`, `ask`, `write`, `verify`, `exit` |

```bash
runbook pass move --runbook [rb] <<'JSON'
{"to": "settle"}
JSON
```

Success, exit 0: `{"ok": true, "from": "gather", "to": "settle"}`. From stage published, `from` is `published`. The stored wait stays as it was (G4). No event is appended (G37).

The legal moves and each one's gate. A move outside this table is refused, a move to the current pass included. The script holds no order among the moves and suggests none; the order an agent tries them in is reference text.

| from | to | gate: every listed condition must hold | name returned in `unmet` where it fails |
| --- | --- | --- | --- |
| any pass | `align` | none | |
| `align` | `size` | an intent record reads confirmed | `no_confirmed_intent` |
| | | a story record exists | `no_story` |
| `size` | `gather` | a size record answers each of repos and sessions | `size_unanswered`, with the questions in `records` as `repos`, `sessions` |
| `gather` | `size` | none | |
| `gather` | `settle` | no assumed record remains | `assumed_remains` |
| | | no must-verify record is open | `must_verify_open` |
| | | a unit record exists | `no_unit` |
| | | where worked_by is coordinator, the waves hold | `waves_problems` |
| `settle` | `gather` | a must-verify record is open | `no_open_must_verify` |
| `settle` | `ask` | a must-determine record is open | `no_open_must_determine` |
| `settle`, `ask` | `write` | no must-verify record is open | `must_verify_open` |
| | | no must-determine record is open | `must_determine_open` |
| `ask` | `settle` | none | |
| `write` | `settle` | none | |
| `write` | `verify` | `validate` reports no problem | `validation_problems` |
| `verify` | `gather`, `write` | none | |
| `verify` | `exit` | `validate` reports no problem | `validation_problems` |
| `exit` | `settle` | none | |
| published | `align`, `settle` | none | |

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `stage_closed` | 1 | `stage` | the stage is approved |
| `move_not_legal` | 1 | `from`, `to` | the table holds no such move |
| `gate_unmet` | 1 | `unmet`, `records`, `problems` | a gate condition fails |

`gate_unmet` always carries all three lists. `unmet` holds every failing condition's name. `records` holds the id of each record a failing condition names. `problems` holds the validation problems (section 3.8) or the waves problems (section 3.15) where one of those conditions fails, and is empty otherwise.

```json
{"ok": false, "reason": "gate_unmet", "unmet": ["assumed_remains", "must_verify_open"], "records": ["assumed-2", "must-verify-1"], "problems": []}
```

### 3.6 `wait set` and `wait clear`

`wait set` takes one of three objects, told apart by `on`. A field of another form is `field_unknown`.

| `on` | other fields | what is stored |
| --- | --- | --- |
| `answer` | `from`, required: `user` or `caller` | `{"on": "answer", "from": ..., "records": [the ids of the must-determine records open now]}` |
| `delegate` | `note`, required string | `{"on": "delegate", "note": ...}` |
| `mission` | `record`, required: the id of a side record | `{"on": "mission", "record": ...}` |

A wait on a planning delegate that cuts a unit into units is a `delegate` wait like any other. The script stores no state of that work, and no wait gates a move.

```bash
runbook wait set --runbook [rb] <<'JSON'
{"on": "mission", "record": "side-1"}
JSON
```

Success, exit 0: `{"ok": true, "wait": {"on": "mission", "record": "side-1"}}`, the stored object.

`wait clear` takes no data. Success, exit 0: `{"ok": true, "wait": {"on": "nothing"}}`.

One wait is stored. `wait set` replaces it, `wait clear` empties it, and no other command touches it except `publish`, `approve`, and `reopen`, which leave or enter stage planning.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `not_planning` | 1 | `stage` | the stage is other than planning |
| `record_missing` | 1 | `id` | `record` names no side record |

### 3.7 `reopen`

No data. Success, exit 0: `{"ok": true}`. The stage becomes planning at the settle pass, waiting on nothing. A run that reads not_started becomes not_approved; a run that reads done or stopped stays as it is until the next `approve` replaces it. Every unit's notes, context files, logs, and landing stay as they are.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `not_closed` | 1 | `stage` | the stage is planning or published |
| `run_live` | 1 | `run` (the state) | the run reads running or finishing (G2) |

### 3.8 `validate`

No data. It checks that the stored data fills every part its plan's form requires and that its parts agree, over every unit at every depth.

Success, exit 0: `{"ok": true}`.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `validation_problems` | 1 | `problems` | a check fails |

Each problem is one object: `code` and the fields its row names. No problem holds a sentence.

| `code` | fields | the defect |
| --- | --- | --- |
| `plan_field_missing` | `field` | a plan field section 3.16 requires here is unset or empty |
| `record_field_missing` | `id`, `field` | a record lacks a field section 3.11 requires here; for a unit, as section 3.2 limits the requirement |
| `worker_field_missing` | `worker`, `field` | a worker lacks a field section 3.17 requires here |
| `unit_without_worker` | `unit` | no worker holds the leaf unit, where worked_by is coordinator and the unit has no landing |
| `unit_in_several_workers` | `unit`, `workers` | two or more workers hold the leaf unit, each by naming it or one of its ancestors |
| `owns_outside_parent` | `unit`, `path` | an `owns` entry of a held unit lies outside its parent's `owns` (section 3.2) |
| `wave_steps_missing` | `wave` | `plan.waves` has no entry for a wave of the stored order |
| `wave_steps_unknown` | `wave` | `plan.waves` has an entry for a wave the stored order lacks |
| `consumer_unknown` | `worker`, `unit` | a researcher's `consumed_by` names no unit record |
| `session_unit_unknown` | `session`, `unit` | a session names no unit record of that name |
| `unit_without_session` | `unit` | no session holds the leaf unit, where the sessions size answer is `several` |
| `repository_block_missing` | `root` | `plan.repositories` has no entry for a recorded repository, where the repos size answer is `several` |
| `waves_problem` | `problem`: one object of section 3.15 | the records' waves do not hold |
| `wave_paths_overlap` | `wave`, `workers`, `path` | two workers hold leaf units of one wave that own one path |
| `isolation_unnamed` | `wave`, `workers`: the count | a wave whose leaf units are held by two or more workers has no isolation size record naming a mechanism |
| `worker_waits_on_other` | `worker`, `unit`, `waits_on` | a leaf the worker holds sits in a later wave than the worker's earliest leaf and waits, by any wait section 3.15 counts, on a leaf another worker holds. One spawn covers every leaf a worker holds, so that leaf would be worked before what it waits on has landed |

A worker that names a unit and one of that unit's ancestors holds the leaf once, and is counted once.

A check added later adds a row here before it ships.

### 3.9 `publish`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `plan_mode_file` | string | yes | an absolute path |

```bash
runbook publish --runbook [rb] <<'JSON'
{"plan_mode_file": "/home/dev/.claude/plans/quiet-otter.md"}
JSON
```

Success, exit 0: `{"ok": true, "sha256": "[the sha256 of plan.md]", "held_sha256": "[the sha256 over the held units' files, or null]"}`. The stage becomes published with the path and both hashes. `plan.md` is the file rendered from the stored data, and it states the top-level units alone; a held unit is stated in the `unit.md` of the unit that holds it (section 9.3). `held_sha256` is the sha256 of the bytes of the `unit.md` of every unit that holds units, concatenated in the order section 9.2 gives for line 172, and null where no unit holds units. The two hashes together cover every unit at every depth. Where the plan-mode file already holds its bytes, the command writes no file and records the same. Otherwise it copies `plan.md` byte for byte and reads the copy back.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `not_at_exit` | 1 | `stage`, `pass` | the stage is neither planning at exit nor published |
| `open_records` | 1 | `records` | a must-verify or must-determine record is open (G9) |
| `validation_problems` | 1 | `problems` | `validate` reports a problem |
| `path_unwritable` | 3 | `path` | the plan-mode file cannot be written, or reads back different |

### 3.10 `approve`

No data, and no verdict: the command reads no answer of the person who approved, and names one reason for each cause it refuses on (G15, G16). Success, exit 0: `{"ok": true, "worked_by": "coordinator"}`. The stage becomes approved with the published hashes, so approval covers a held unit through `held_sha256`. The run record is replaced by one reading not_started. Each unit's landing is stored on the unit and stays (section 3.29).

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `not_published` | 1 | `stage` | the stage is other than published |
| `plan_changed` | 1 | none | `plan.md` no longer hashes to the published `sha256`, or the held units' files no longer hash to the published `held_sha256` |
| `plan_mode_file_changed` | 1 | `path` | the plan-mode file is missing or no longer hashes to the published sha256 (G36) |
| `open_records` | 1 | `records` | a must-verify or must-determine record is open (G9) |
| `no_unit` | 1 | none | no unit record exists |

### 3.11 `record add`

The object's `kind` selects its fields. A field of another kind is `field_unknown`.

| `kind` | required fields | optional fields | status at add |
| --- | --- | --- | --- |
| `intent` | `text` | | open |
| `story` | `text`, `done_when` | `check` | none |
| `size` | `question`, `answer`, `fact` | | none |
| `tool` | `job`, `text` | | none; its `source` is `found` |
| `decision` | `text`, `source` | `status`, default `open`; `where` | as given |
| `known` | `text`, `source` | `read_on`, default today | none |
| `assumed` | `text`, `evidence` | | none |
| `must-verify` | `text`, `check` | | open |
| `must-determine` | `text` | | open |
| `contract` | `name`, `status`, `boundary` | `declared_in`, `language`, `statement`, `data`, `open_detail`, `relied_on_by`, `change` | as given |
| `unit` | `name`, `changes`, `owns` | `parent`, `provides`, `consumes`, `waits`, `makes_true`, `behaviors`, `owes`, `known_in_advance`, `delegates`, `settle`, `further`, `repository`, `edits`, `test_first`, `check`, `commit` | none |
| `side` | `text` | | running |

| field | type | allowed values |
| --- | --- | --- |
| `text`, `done_when`, `fact`, `evidence`, `check`, `boundary`, `changes` | string | any |
| `question` | string | `repos`, `sessions`, `isolation` |
| `answer` | string | for `repos`: `one`, `several`. For `sessions`: `one`, `several`. For `isolation`: `one-at-a-time`, or any other string, which names the setup's mechanism. The detail goes in `fact` (G26) |
| `job` | string | any; `asking` marks the record of the asking tool; `tools` writes `commit_hooks`, `task_runner`, `tracker` |
| `source` | string | for a decision: `said`, `shown`, `inferred`. For a known record: any string |
| `where` | string | for a decision: where it was said or shown, or what it was inferred from. `validate` requires it in a brief plan |
| `status` | string | for a decision: `open`, `confirmed`. For a contract: `open`, `fixed` |
| `read_on` | string | a date as `YYYY-MM-DD` |
| `name` | string | for a contract, any; for a unit, matches `[A-Za-z0-9][A-Za-z0-9._-]*`, since it names the unit's directory (section 1.6). It becomes the record's id |
| `parent` | string | the name of the unit record that holds this unit (section 3.2). Absent, the unit is top-level |
| `owns` | array of strings, one or more | each a path or `path#region` |
| `provides`, `consumes` | array of strings | each a contract's name |
| `waits` | array of objects | each `{"unit": string, "needs": string}`; `unit` names a unit at any depth (section 3.2) |
| story `check` | object | `{"command": string, "result": string, "false_pass": string}`: the story's check, its passing result, and each way it could pass with the defect present and what closes that. `validate` requires it |
| `declared_in` | string | the file a contract's declaration lives in. `validate` requires it |
| `statement`, `language` | string | the signature, types, or format in full, and the language of its code block. `validate` requires `statement` |
| `data` | string | what goes in and what comes out across the contract. `validate` requires it in a brief plan |
| `open_detail` | string | for an open contract: what stays open, which unit closes it, and how that unit tells its consumers. `validate` requires it where the status is open |
| `relied_on_by` | string | the callers, tests, or files that rely on the contract. `validate` requires it in a lean plan |
| `change` | string | `stays`, `becomes`. `validate` requires it in a lean plan |
| `makes_true` | string | one sentence: what a person or a consuming unit observes once the unit lands. `validate` requires it in a brief plan |
| `behaviors` | array of strings | one behavior per entry, with what shows it. `validate` requires one or more in a brief plan |
| `owes`, `settle` | string | each kind of output beyond the source; what the worker settles alone. `validate` requires both in a brief plan |
| `known_in_advance` | string | each fact planning found that reading the owned paths would miss. `validate` requires it |
| `delegates` | string | each part given to a delegate; unset renders as none |
| `further` | array of `{"label": string, "text": string}` | each line made for this unit alone, such as the order a migration's steps run in. Each renders as `- [label]: [text]` after known in advance, wherever the unit's lines are rendered in full: its `unit.md`, and a lean plan's Work. `validate` never requires it |
| `repository` | string | the `name` of an entry of `plan.repositories`. `validate` requires it where the repos size answer is `several` |
| `edits` | array of objects | each `{"path": string, "symbol": string, "change": string}`. `validate` requires one or more in a lean plan |
| `test_first`, `commit` | string | the behavior the first failing test pins; the commit rule. `validate` requires both in a lean plan |
| unit `check` | string | the command that runs only this change's tests, its passing result, and the defect it catches. `validate` requires it in a lean plan |

```bash
runbook record add --runbook [rb] <<'JSON'
{"kind": "unit",
 "name": "palette",
 "changes": "Move the colour table out of the render file into a module of its own.",
 "owns": ["src/meter/palette.ts", "src/meter/render.tsx#colours"],
 "provides": ["palette-api"],
 "waits": [{"unit": "tokens", "needs": "the token type it colours"}]}
JSON
```

Success, exit 0: `{"ok": true, "id": "palette"}`. A unit's or a contract's id is its name. Every other id is the kind, a hyphen, and the next number of that kind, such as `story-2`.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `id_taken` | 1 | `id` | a record already has the name, at whatever depth |
| `record_missing` | 1 | `id` | `parent` names no unit record |
| `size_exists` | 1 | `id` | a size record already answers the question |

### 3.12 `record set`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `id` | string | yes | a record's id |
| any field its kind may change | as in 3.11 | no | see the first table below |
| `status` | string | no | see the second table below |
| one evidence object | object | where the status move requires it | see the second table below |

The object must change something: an `id` alone is `field_missing` with `field` `status`.

Fields each kind may change. An array replaces the stored one, and an empty array clears it. A unit's `parent` takes a unit's name or `null`; `null` makes the unit top-level. A changed `parent` moves the unit's directory, with the units it holds, as section 1.6 says.

| kind | fields |
| --- | --- |
| intent, must-determine, side | `text` |
| story | `text`, `done_when`, `check` |
| size | `answer`, `fact` |
| tool | `job`, `text` |
| decision | `text`, `source`, `where` |
| known | `text`, `source`, `read_on` |
| assumed | `text`, `evidence` |
| must-verify | `text`, `check` |
| contract | `boundary` and every optional field of section 3.11 |
| unit | `changes`, `owns`, and every optional field of section 3.11 |

Status moves. A move this table does not hold, a move to the status the record already reads included, is refused as `status_move_made` (G23).

| kind | from | to | evidence object, required | what the move creates |
| --- | --- | --- | --- | --- |
| intent | open | `confirmed` | `confirmed_by`: `{"who": string, "words": string}` | nothing |
| intent | confirmed | `open` | none | nothing; the stored `confirmed_by` is removed |
| decision | open | `confirmed` | none | nothing |
| decision | confirmed | `open` | none | nothing |
| contract | open | `fixed` | none | nothing |
| contract | fixed | `open` | none | nothing |
| must-verify | open | `checked` | `known`: `{"text": string, "source": string}` | a known record read today |
| must-determine | open | `answered` | `decision`: `{"text": string, "source": "said" or "shown" or "inferred", default "said", "where": string, optional}` | a confirmed decision record |
| side | running | `landed` | `commit`: `{"sha": string, "subject": string}` | nothing |

An evidence object without its status move is `field_unknown`.

```bash
runbook record set --runbook [rb] <<'JSON'
{"id": "must-determine-1",
 "status": "answered",
 "decision": {"text": "Keep the sixteen-colour fallback for terminals without truecolor.", "source": "said"}}
JSON
```

Success, exit 0: `{"ok": true, "id": "must-determine-1", "status": "answered", "created": ["decision-3"]}`. `status` is null for a kind without one. `created` is always a list.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `record_missing` | 1 | `id` | no record has the id, or `parent` names no unit record |
| `parent_cycle` | 1 | `id` | `parent` names the unit itself or a unit under it |
| `status_move_made` | 1 | `id`, `status` (what the record reads now) | the move is not in the table |

A field the record's kind cannot change is `field_unknown`. A `status` the kind never takes is `field_invalid`.

### 3.13 `record drop`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `id` | string | yes | a record's id |

```bash
runbook record drop --runbook [rb] <<'JSON'
{"id": "assumed-2"}
JSON
```

Success, exit 0: `{"ok": true}`. No event is appended (G37). Dropping a unit removes its `unit.md` and with it its directory.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `record_missing` | 1 | `id` | no record has the id |
| `unit_has_units` | 1 | `unit`, `units` | the unit holds units |
| `unit_has_files` | 1 | `unit` | the unit has a note, a context file, a log, or a landing |

### 3.14 `tools`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `path` | string | yes | an existing directory, inside the repository to inspect |

```bash
runbook tools --runbook [rb] <<'JSON'
{"path": "/work/term-app"}
JSON
```

Success, exit 0: `{"ok": true, "repository": {...}, "tools": ["tool-2", "tool-3"]}`. `repository` is today's object with `root`, `primary`, `trunk`, `trunk_source`, and `remote_host` (`cli/tools.py:128-129`), or null outside a git repository. `tools` lists the id of every tool record the findings map to, those recorded by an earlier call included. The repository is recorded in the run book where it was not (`cli/state.py:371-383`). A second call adds no duplicate.

Refused: only sections 1.3 and 1.4. A `path` that is no directory is `path_unreadable`.

### 3.15 `waves`

No data. Success, exit 0:

```json
{"ok": true, "waves": [["tokens"], ["palette", "legend"]], "widest": 2, "longest": 2,
 "open_contracts": [{"name": "palette-api", "frees": ["legend"]}],
 "hotspots": [{"path": "src/meter/render.tsx", "units": ["palette", "legend"]}]}
```

The fields are today's (`cli/waves.py:141-196`). The order is stored.

The order holds leaves alone (section 3.2), from every depth, and each leaf is placed by three things: the `waits` stored on it, the `waits` stored on each of its ancestors, and, as today, the providers of each open contract it consumes. A wait that names a unit which holds units counts as a wait on every leaf under that unit. `hotspots` and `path_owned_twice` compare the `owns` of leaves. A unit that holds units is in no wave; where a rendered line gives its wave, it gives the first and the last wave of the leaves under it.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `no_unit` | 1 | none | no unit record exists |
| `waves_problems` | 1 | `problems` | the leaves cycle, two leaves of one wave own one path, or a unit names a missing unit or contract |

Each problem is one object: `code` and the fields its row names.

| `code` | fields | the defect |
| --- | --- | --- |
| `wait_names_no_unit` | `unit`, `waits_on` | a unit, at any depth, waits on a name no unit record has |
| `contract_not_recorded` | `unit`, `contract` | a unit, at any depth, provides or consumes a name no contract record has |
| `units_cycle` | `units` | leaves wait on each other in a cycle; a wait that names one of the waiting unit's own ancestors, or a unit under it, is such a cycle |
| `path_owned_twice` | `units`, `path` | two leaves own one path or region and neither waits on the other |

### 3.16 `plan set` and `plan read`

`plan set` takes any subset of the fields below, one or more. Each field given replaces the stored value whole.

"Required by `validate`" names when `validate` returns `plan_field_missing` for the field. "lean" and "brief" are the plan's form, as `status` prints it.

| field | type | required by `validate` | fills |
| --- | --- | --- | --- |
| `title` | string | always | the title line |
| `goal` | string | always | the Goal line |
| `branch` | string | lean | the Glossary's branch line |
| `glossary` | array of `{"term": string, "meaning": string}` | never | the Glossary's further lines |
| `early_stops` | string | brief | each early stop the plan allows |
| `starting_state` | string | brief | the state the work starts from |
| `perspective` | string | brief | Perspective |
| `task` | string | brief | Task |
| `read_first` | array of `{"document": string, "sections": string}` | never | Read first; the part is rendered where the list holds an entry |
| `amendments` | array of strings | never | Amendments; rendered where the list holds an entry |
| `unchanged_modules` | array of `{"name": string, "path": string}` | never | the Module map's rows for code the plan leaves alone |
| `contracts_none` | string | no contract record exists | what was read to know there is none |
| `coordinator_agent_type` | string | worked_by is coordinator | the Roster's first row |
| `conventions` | array of strings | never | Shared conventions |
| `messages` | array of `{"event", "from", "to", "holds"}`, each a string | never | the Messages table |
| `escalation_kinds` | array of strings | never | the further kinds Escalation names |
| `waves` | array of `{"wave": integer, "before": string, "create": array of strings, "ends_when": string}` | worked_by is coordinator: one entry per wave of the stored order | each wave's steps; an empty `create` renders as nothing to create |
| `finish` | `{"on_trunk": string, "simplify": boolean, "suites": array of {"command", "result"}}` | worked_by is coordinator | the finish block |
| `tooling` | array of `{"command": string, "result": string, "date": "YYYY-MM-DD"}`, one or more | always | Tooling; in a lean plan, Verification's first bullet |
| `constraints` | string | always | Constraints |
| `invitations` | string | brief | Invitations |
| `suite` | `{"command": string, "result": string}` | always | Verification's suite bullet |
| `person_checks` | array of `{"steps": string, "result": string}` | never | Verification's bullets for a person |
| `repositories` | array of `{"root": string, "name": string, "ships": string, "reaches": string, "rules": string, "checks": array of {"command", "result", "date"}}` | the repos size answer is `several`: one entry per recorded repository | the repository blocks |
| `sessions` | array of `{"name": string, "units": array of strings}` | the sessions size answer is `several` | Work split per session. Each entry of `units` names a unit at any depth, and the session holds every unit under it (section 3.2). `name` matches `[A-Za-z0-9][A-Za-z0-9._-]*`, since that session's handoff note is `handoffs/[name].md` (section 1.6) |

```bash
runbook plan set --runbook [rb] <<'JSON'
{"goal": "The usage meter draws in the terminal's own sixteen colours and in truecolor.",
 "tooling": [{"command": "bun test", "result": "214 pass, 0 fail", "date": "2026-12-19"}],
 "suite": {"command": "bun test", "result": "0 fail"}}
JSON
```

Success, exit 0: `{"ok": true}`.

Refused: only sections 1.3 and 1.4. An empty object is `field_missing` with `field` `title`.

`plan read` takes no data. Success, exit 0: `{"ok": true, "plan": {...}}`, holding every field of the table, null where unset.

### 3.17 `worker set`, `worker drop`, `worker read`

A worker is one row of the Roster. A worker of role `worker` or `integrator` is an assignment: it names the units one agent carries out, and its fields are rendered into the `unit.md` of each leaf it holds (section 3.2). A worker of role `researcher` is a question: it holds no unit, and it has the directory `questions/[name]/` (section 1.6). No worker has a directory under `units/`, and nothing an agent writes during a run is stored under a worker's name except a researcher's answer.

`worker set` stores the object whole, replacing a worker of the same name. The units' notes, context files, logs, and landings are untouched by it.

A planning delegate is no worker. An agent the planner starts while planning, for a read, a check, a design, or to cut a unit into units, gets no `worker set` and no Roster row. What it returns that is kept is stored with `document put` (section 3.19), or with `context put` for the unit it bears on (section 3.23).

Every role takes these fields, all required:

| field | type | allowed values |
| --- | --- | --- |
| `name` | string | matches `[A-Za-z0-9][A-Za-z0-9._-]*`; the Roster name, and for a researcher the name of its directory |
| `role` | string | `worker`, `integrator`, `researcher` |
| `agent_type`, `model`, `effort` | string | what the spawn call takes |
| `work` | string | one sentence: what it builds, changes, or finds out |

The role selects the rest. A field of another role is `field_unknown`.

| role | field | type | required by `validate` | fills |
| --- | --- | --- | --- | --- |
| `worker`, `integrator` | `units` | array of strings, one or more | at set | the units it holds, in order. Each names a unit at any depth, and the worker holds every unit under it |
| | `summary` | string | always | the title of each held leaf's `unit.md` |
| | `checks` | `{"command": string, "result": string}` | always | the checks line |
| | `hook_runs` | string | always | what the commit hook runs |
| | `commit_rule` | string | `lane` is unset | the commit and land line of a worker without a lane |
| | `skills`, `delegates`, `provisioning` | string | never; unset renders as none | the lines of those names in a lane's body |
| | `lane` | string | the isolation size answer is other than `one-at-a-time` | the lane's name, in the lane entry's heading |
| | `base` | string | as `lane` | the state the workspace starts from |
| | `workspace` | array of strings | as `lane` | the commands that make the workspace |
| | `isolation_rules` | string | as `lane` | what the setup provides, and each rule the worker follows |
| | `landing_steps` | string | as `lane` | how this setup commits and lands; the commit and land line of a lane |
| | `early_start` | `{"wave": integer, "sync": string}` | never; unset renders as none on both lines | `wave`: the earlier wave whose create step makes this lane's workspace, on the lane entry's line. `sync`: the command that brings the trunk's new commits into the workspace, on the lane body's line |
| `researcher` | `wave` | integer | at set | the wave it starts in |
| | `summary` | string | always | the title of its `question.md` |
| | `question` | string | always | the question line |
| | `consumed_by` | string | always | the unit that builds on the answer |

A worker's fields are stored once and rendered into each leaf it holds. The `lane` field selects the body rendered there: the lane body where it is set, the unit body where it is not (section 9.3). A researcher's fields are rendered into `questions/[name]/question.md`, and its answer is always `questions/[name]/answer.md`.

```bash
runbook worker set --runbook [rb] <<'JSON'
{"name": "palette-worker", "role": "worker", "agent_type": "general-purpose", "model": "sonnet", "effort": "medium",
 "work": "Moves the colour table into a module of its own.",
 "units": ["palette"], "summary": "the palette module",
 "checks": {"command": "bun test src/meter/palette.test.ts", "result": "0 fail"},
 "hook_runs": "biome format, biome lint, tsc",
 "commit_rule": "One commit through the hooks, subject in the imperative."}
JSON
```

Success, exit 0: `{"ok": true, "created": true, "file": null}`. `created` is false where the call replaced a worker. `file` is the path of `question.md` for a researcher, and null for every other role.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `record_missing` | 1 | `id` | `units` names no unit record |
| `worker_has_files` | 1 | `worker` | the stored worker of that name is a researcher with an answer, and the call gives it another role |

`worker drop` takes `{"name": string}`. Success, exit 0: `{"ok": true}`. The stored worker is removed, and for a researcher its `question.md` and its directory. The units it held stay as they are, with their notes, context files, logs, and landings.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `worker_missing` | 1 | `worker` | no worker of that name is stored |
| `worker_has_files` | 1 | `worker` | the worker is a researcher with an answer |

`worker read` takes `{"name": string}`. Success, exit 0:

```json
{"ok": true,
 "worker": {"name": "palette-worker", "role": "worker", "...": "every stored field"},
 "holds": ["palette"],
 "plan": {"glossary": [], "constraints": "...", "conventions": []},
 "file": null, "answer": null,
 "runbook": "[rb]"}
```

`holds` lists the names of the leaves the worker holds, in the stored order of the waves and, before `waves` has stored one, in the order added; it is empty for a researcher. `file` and `answer` are the paths of a researcher's `question.md` and of its `answer.md` where one is stored; each is null otherwise. The response holds no unit's record: an agent reads each unit it holds with `unit read`. Refused: `worker_missing`, exit 1, with `worker`.

### 3.18 `record list`

No data. Success, exit 0: `{"ok": true, "records": [...]}`, every record with every stored field, in the order added.

Refused: only the reasons of section 1.3.

### 3.19 `document put` and `document read`

A document is a free text file under `plan-documents/` (section 1.6): what planning produces and keeps, such as a design note, the alignment, or what a planning delegate returned.

`document put` reads the JSON object alone on the first line, a blank line, and then the file's content, taken byte for byte to the end of the input. A document of the same name is replaced.

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `name` | string | yes | a file name matching `[A-Za-z0-9][A-Za-z0-9._-]*`, other than `readiness.md` |

```bash
runbook document put --runbook [rb] <<'TEXT'
{"name": "alignment.md"}

The meter keeps its sixteen-colour fallback; truecolor is added beside it.
TEXT
```

Success, exit 0: `{"ok": true, "file": "[rb]/plan-documents/alignment.md", "created": true}`. `created` is false where the call replaced a document.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `body_missing` | 2 | none | no blank line follows the object, or no content follows the blank line |
| `stage_closed` | 1 | `stage` | the stage is approved (section 1.4) |

`document read` takes `{"name": string}`. Success, exit 0: `{"ok": true}` as the first line, a blank line, then the text. Refused: `document_missing`, exit 1, with `name`, where `document put` stored no document of that name; `readiness.md` is rendered, so it is `document_missing` too.

### 3.20 `handoff write` and `handoff read`

A handoff note closes one session's part of a plan whose sessions size answer is `several`. The script renders it at `handoffs/[session].md` (section 1.6) and fills its date, its plan path, and its run line itself.

`handoff write` takes these fields, all required. A field with nothing to report holds an empty array or the string `none`.

| field | type | fills |
| --- | --- | --- |
| `session` | string, a name in `plan.sessions` | which note |
| `starts_at` | string | the part the next session starts at |
| `landed` | array of `{"sha": string, "subject": string, "base": string}` | landed |
| `state` | string | each branch and workspace still open |
| `waiting_on` | string | what the next session waits on, and what shows it arrived |
| `learned` | array of strings | each fact the plan lacks, with its source |
| `changed` | array of strings | each contract or decision amended since approval |
| `open` | array of strings | each question still unanswered |
| `first_step` | string | the one command the next session runs first, and its expected result |

Success, exit 0: `{"ok": true, "file": "[rb]/handoffs/[session].md"}`. Every stage accepts it. Refused: `session_missing`, exit 1, with `session`.

`handoff read` takes `{"session": string}`. Success, exit 0: `{"ok": true, "handoff": {...}}`, the stored object. Refused: `session_missing`, and `handoff_missing` where the session has no note yet, both exit 1 with `session`.

### 3.21 `run start`

No data. Success, exit 0: `{"ok": true, "wave": 1, "waves": [["tokens"], ["palette", "legend"]]}`. The run reads running at wave 1 with no workers, the waves of leaves are stored, and a `run-start` event is appended.

Refused: `run_not_startable`, exit 1, with `run` (the state), unless the run reads not_started.

### 3.22 `run check`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `command` | string | yes | the command that ran |
| `result` | string | yes | `passed`, `failed` |
| `detail` | string | yes | the output line that decided the result |
| `story` | string | no | a story record's id; absent for a check on the whole |

```bash
runbook run check --runbook [rb] <<'JSON'
{"story": "story-1", "command": "bun test src/meter/palette.test.ts", "result": "passed", "detail": "12 pass, 0 fail"}
JSON
```

Success, exit 0: `{"ok": true}`. A `check` event is appended.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `run_not_live` | 1 | `run` | the run reads neither running nor finishing |
| `record_missing` | 1 | `id` | `story` names no story record |

### 3.23 `context put`, `context read`, `answer put`, `answer read`, and `log put`

A context file is a free file in one unit's `context/` (section 1.6): a file that bears on that unit's work and is handed on. A planner writes one ahead of the run for what it prepared for the unit, and the unit's agent writes one during the run for a result another unit reads. An answer is the one free file of a researcher. A log is a free file in a `logs/` directory: raw output, such as a command's output or a trace. Every stage accepts all five commands, from any caller.

`context put` reads the JSON object alone on the first line, a blank line, and then the file's content, taken byte for byte to the end of the input. A context file of the same unit and name is replaced.

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `unit` | string | yes | the name of a unit record, at any depth |
| `name` | string | yes | a file name matching `[A-Za-z0-9][A-Za-z0-9._-]*` |

```bash
runbook context put --runbook [rb] <<'TEXT'
{"unit": "palette", "name": "fallback-table.tsv"}

index	name	hex
8	bright-black	#555555
TEXT
```

Success, exit 0: `{"ok": true, "file": "[rb]/units/meter-colours/units/palette/context/fallback-table.tsv", "created": true}`.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `body_missing` | 2 | none | no blank line follows the object, or no content follows the blank line |
| `record_missing` | 1 | `id` | `unit` names no unit record |

`context read` takes `{"unit": string, "name": string}`. Success, exit 0: `{"ok": true}` as the first line, a blank line, then the content. Any unit's context file is read this way, so a unit that builds on another's result names that other unit. Refused, both exit 1: `record_missing` with `id`, and `context_missing` with `unit` and `name`.

`answer put` reads the JSON object alone on the first line, a blank line, and then the answer, taken byte for byte to the end of the input. The file is always `questions/[worker]/answer.md`, and an answer stored before is replaced.

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `worker` | string | yes | the Roster name of a worker whose role is `researcher` |

```bash
runbook answer put --runbook [rb] <<'TEXT'
{"worker": "contrast-reader"}

Bright black reads at 4.6 to 1 on the default background in all three sampled terminals.
TEXT
```

Success, exit 0: `{"ok": true, "file": "[rb]/questions/contrast-reader/answer.md", "created": true}`.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `body_missing` | 2 | none | no blank line follows the object, or no content follows the blank line |
| `worker_missing` | 1 | `worker` | no worker of that name is stored, or its role is other than `researcher` |

`answer read` takes `{"worker": string}`. Success, exit 0: `{"ok": true}` as the first line, a blank line, then the answer. Refused, both exit 1 with `worker`: `worker_missing`, and `answer_missing` where the researcher has no answer yet.

A researcher has no notes and no `logs/` of its own. A data file it hands to the unit that builds on its answer is a context file of that unit.

`log put` takes one JSON object and no content below it. The script copies the bytes of the file `source` names and leaves that file as it is. A log of the same place and name is replaced.

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `name` | string | yes | a file name matching `[A-Za-z0-9][A-Za-z0-9._-]*`; without `unit`, other than `coordinator-log.md` |
| `source` | string | yes | the absolute path of an existing file outside the run book |
| `unit` | string | no | the name of a unit record, at any depth. Given, the log goes into that unit's `logs/`; absent, into the top-level `logs/` |

```bash
runbook log put --runbook [rb] <<'JSON'
{"unit": "palette", "name": "palette-tests.log", "source": "/tmp/palette-tests.log"}
JSON
```

Success, exit 0: `{"ok": true, "file": "[rb]/units/meter-colours/units/palette/logs/palette-tests.log", "created": true}`. No command reads a log back; `file` is its path, and `status` and `unit read` list its name.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `record_missing` | 1 | `id` | `unit` names no unit record |
| `path_unreadable` | 3 | `path` | `source` cannot be read |

A `source` that is relative, or that lies inside the run book, is `field_invalid` with `field` `source`.

### 3.24 `wave end`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `wave` | integer | yes | the run's current wave |

```bash
runbook wave end --runbook [rb] <<'JSON'
{"wave": 1}
JSON
```

Success, exit 0: `{"ok": true, "run": "running", "wave": 2}`, or `{"ok": true, "run": "finishing"}` after the last wave. A `wave-end` event is appended.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `run_not_running` | 1 | `run` | the run reads other than running |
| `wave_mismatch` | 1 | `wave` (the run's) | `wave` differs from the run's wave |
| `units_not_landed` | 1 | `units`, `workers` | a leaf of waves 1 to this one that a stored worker holds has no landing, listed in `units`; or a researcher still reads running or blocked, listed in `workers` (spec R4) |

A leaf that no stored worker holds is asked no landing. In a plan its session works itself no worker is stored, so `wave end` passes on the wave number alone, and that session reaches finishing with `run start`, `run check`, and `wave end` for wave 1.

### 3.25 `run finish`

No data. Success, exit 0: `{"ok": true}`. The run reads done, and a `run-finish` event is appended.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `run_not_finishing` | 1 | `run`, and `wave` while running | the run reads other than finishing |
| `stories_unchecked` | 1 | `records` | a story's newest check event is missing or reads failed |

### 3.26 `run stop`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `why` | string | yes | any |

```bash
runbook run stop --runbook [rb] <<'JSON'
{"why": "The palette contract cannot hold; the plan reopens."}
JSON
```

Success, exit 0: `{"ok": true}`. The run reads stopped with `why`, and a `run-stop` event is appended.

Refused: `run_not_stoppable`, exit 1, with `run`, where the run reads not_approved, done, or stopped.

### 3.27 `worker spawn`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `worker` | string | yes | the worker's Roster name |
| `agent_type`, `agent_id`, `model`, `effort` | string | yes | what the spawn used and returned |

```bash
runbook worker spawn --runbook [rb] <<'JSON'
{"worker": "palette-worker", "agent_type": "general-purpose", "agent_id": "a41c9", "model": "sonnet", "effort": "medium"}
JSON
```

Success, exit 0: `{"ok": true, "attempt": 1}`. The worker reads running, and a `spawn` event is appended. `attempt` is 1 plus the number of the worker's reports that read failed; a report of `blocked:` raises no count.

A spawn, a report, an attempt count, and the overlap check are the running agent's, so they are keyed by the worker. A worker reads landed once every leaf it holds has a landing (section 3.29); a landing stays across a `reopen` and a new `approve`, so in the new run such a worker still reads landed. Only a start after a report of failed counts toward a worker's two starts. A worker that reads blocked takes a fresh spawn under the same name at the attempt it is on, as many times as it asks; a worker that reads failed on attempt 1 takes a second spawn as attempt 2. The fresh agent finds what the earlier one wrote through `unit read`.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `run_not_running` | 1 | `run` | the run reads other than running |
| `worker_missing` | 1 | `worker` | no worker of that name is stored |
| `worker_active` | 1 | `worker`, `status` | the worker reads running, answered, or landed |
| `attempts_spent` | 1 | `worker`, `status` | the worker reads failed on attempt 2 (G20) |
| `paths_overlap` | 1 | `worker`, `other_worker`, `path` | a path owned by a leaf this worker holds overlaps one owned by a leaf of another worker that reads running or blocked (G18) |

### 3.28 `worker report`

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `worker` | string | yes | the worker's Roster name |
| `first_line` | string | yes | the report's first line as written, or `no report` |

```bash
runbook worker report --runbook [rb] <<'JSON'
{"worker": "palette-worker", "first_line": "blocked: does the fallback table keep bright black?"}
JSON
```

Success, exit 0: `{"ok": true, "status": "blocked"}`. The first line decides the status as today (spec W2): `blocked:` gives blocked and stores the question; `landed` leaves running; for a researcher, any other line except `no report` gives answered; anything else gives failed and stores the line. A `report` event is appended.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `run_not_live` | 1 | `run` | the run reads neither running nor finishing |
| `worker_not_reporting` | 1 | `worker`, `status` (or `not_spawned`) | the worker reads neither running nor blocked |

### 3.29 `unit land`

A landing is stored on the unit it lands, and a unit takes one landing. One call records one leaf; a worker that holds several leaves has one call per leaf, and two leaves may name the same commit.

| field | type | required | allowed values |
| --- | --- | --- | --- |
| `unit` | string | yes | the name of a leaf unit, at any depth |
| `base` | string | yes | a commit SHA of 7 to 64 hex digits: where the change starts |
| `landed` | string | yes | a commit SHA of 7 to 64 hex digits: the commit on the trunk |
| `branch` | string | no | the branch the change came from |
| `rebase` | string | no | `none`, `clean`, `resolved` |
| `resolved_files` | array of strings, one or more | exactly where `rebase` is `resolved` | each a file path |

```bash
runbook unit land --runbook [rb] <<'JSON'
{"unit": "palette", "base": "4be1c02", "landed": "9d3e7aa", "rebase": "resolved", "resolved_files": ["src/meter/render.tsx"]}
JSON
```

Success, exit 0: `{"ok": true, "landing": {"unit": ..., "worker": ..., "base_sha": ..., "landed_sha": ..., "range": ..., "diff": ..., "subject": ...}}`, with `branch` and `rebase` where given (`cli/run.py:431-443`). `worker` is the name of the stored worker that holds the unit, or null. A `landed` event is appended, and the worker reads landed once every leaf it holds has a landing.

The command asks no stored worker and no spawn: the session that works a plan itself records its unit's landing with the same call.

The landing stays on the unit across a `reopen` and a new `approve`. In a later run `wave end` counts it, `worker spawn` refuses a worker whose every leaf has one as `worker_active`, and work that redoes a landed unit is a new unit record.

| reason | exit | fields | returned when |
| --- | --- | --- | --- |
| `run_not_live` | 1 | `run` | the run reads neither running nor finishing (G21) |
| `record_missing` | 1 | `id` | `unit` names no unit record |
| `unit_has_units` | 1 | `unit`, `units` | the unit holds units |
| `already_landed` | 1 | `unit` | the unit has a landing |
| `no_repository` | 1 | none | the run book records no repository |
| `commit_unknown` | 1 | `sha` | a SHA is a commit in no recorded repository |
| `no_trunk` | 1 | `root` | the repository was recorded on no branch, or its trunk is no longer a branch |
| `not_on_trunk` | 1 | `sha` | `landed` is not on the trunk |
| `base_not_ancestor` | 1 | `sha` | `base` is not an ancestor of `landed` |

## 4. Map from today's script

Every command and flag today's parser defines (`cli/*.py` `register` functions, and `runbook.py:1-11`).

| today | new design |
| --- | --- |
| `--runbook DIR`, on every command but `init` and `show` | `--runbook DIR`, unchanged |
| `-h`, `--help` | `--help`, printing usage and field names |
| exit codes 0, 1, 2, 3 | unchanged in meaning |
| exit code 4, a run book without state | exit 3, reason `state_missing` |
| one error line on standard error | removed: every outcome is the JSON object of section 1.2 |
| a lint problem's `check` number and `message`; a waves problem's sentence | a `code` per defect with named fields (sections 3.8 and 3.15); the checks of a template's text go, since the script writes that text |
| `init` | `open` |
| `init --plan-name` | `open` field `name` |
| `init --home` | `open` field `home_template` |
| `init --data` | `open` field `plugin_data` |
| `init --cwd` | `open` field `directory`, now required |
| `init --parent` | removed with subplans: a part of a plan is a unit that holds units, added with `record add` and the field `parent` (section 3.2) |
| `init --form` | removed: `plan.md` is rendered from the stored data |
| `init --file` | removed: each unit's `unit.md` is rendered from its record and from the worker that holds it |
| `status` | `status`, always exit 0, with `units`, `workers`, and `questions` in place of the worker-file list, with `documents`, `handoffs`, and `logs` in place of the artifact lists, and without `parent`, `subplans`, `worked_by_source`, `other_artifacts`, `views_edited`, and nested status objects |
| `adopt` | removed: old run books need no migration, so no command builds a state for a run book that lacks one |
| `line add` | `record add` |
| `line add --kind` | field `kind` |
| `line add --kind size --question subplans` | removed with subplans: the size question has no such value, and no gate asks for it |
| `line add --name` | field `name` |
| `line add --status`, `line set --status` | field `status` |
| `--text`, `--done-when`, `--question`, `--answer`, `--fact`, `--job`, `--source`, `--read-on`, `--evidence`, `--check`, `--boundary`, `--changes`, `--owns`, `--provides`, `--consumes` | fields `text`, `done_when`, `question`, `answer`, `fact`, `job`, `source`, `read_on`, `evidence`, `check`, `boundary`, `changes`, `owns`, `provides`, `consumes` |
| `--waits 'UNIT: needs'` on a unit | field `waits`, a list of `{"unit", "needs"}` |
| `line set ID` | `record set` field `id` |
| `line set --by` | evidence object `confirmed_by` with `who` and `words` |
| `line set --known-text`, with `--source` on a checked must-verify | evidence object `known` with `text` and `source` |
| `line set --text`, with `--source` on an answered must-determine | evidence object `decision` with `text` and `source` |
| `line set --sha`, `--subject` | evidence object `commit` with `sha` and `subject` |
| `line set ID --check` on an assumed record, which converts it | removed: `record drop` the assumed record, then `record add` a must-verify record |
| `line drop ID` | `record drop` field `id`, appending no event |
| `pass --to` | `pass move` field `to` |
| `pass --to [current pass] --waits VALUE` | `wait set`; `--waits nothing` is `wait clear` |
| `--waits answer:user`, `answer:caller` | `{"on": "answer", "from": ...}` |
| `--waits delegate:NOTE` | `{"on": "delegate", "note": ...}` |
| `--waits mission:LINE` | `{"on": "mission", "record": ...}` |
| `--waits subplans` | removed with subplans: a wait on a planning delegate is `{"on": "delegate", "note": ...}` |
| `pass --reopen` | `reopen` |
| `next` | removed: the script instructs nothing. Gates answer through `pass move`, and move order, judge items, and which text to read are reference text |
| `next --names-only` | removed with `next` |
| `waves --runbook` | `waves` |
| `waves --readiness` | removed: it read the legacy file that `adopt` served |
| `tools --repo` | `tools` field `path`, now required |
| `tools --runbook` | `tools --runbook`, now required; a call always records |
| `show NAME` | removed: an agent reads a reference with its own file tool, at a path its instructions hold. The first design's `prompt` command, which printed the file, is removed with it, and so is its reason `prompt_unknown` |
| `show --list` | removed: the skill's entry file lists the names |
| `read --file`, `--section` | removed: no command returns a rendered file, and none takes a path. `plan read`, `unit read`, `worker read`, `record list`, and `handoff read` return the data, `document read` a document's text, `context read` a context file's content, and `answer read` a researcher's answer |
| `put --file` | no command takes the path. For `plan.md`, `plan set`; for a unit's file, `record set` and `worker set`; for text planning keeps, `document put` field `name`; for a file that bears on a unit, `context put` fields `unit` and `name`; for a researcher's answer, `answer put`; for raw output, `log put`; for a handoff note, `handoff write` |
| `put --design`, `--output` | `--design` is `document put`, and `--output` is `context put` or, for a researcher, `answer put`; the command names the kind, and the first design's field `kind` is removed |
| `put --from`, `edit --from` | `--from FILE` on every data-carrying command |
| `edit --file` | removed: a change is `plan set`, `worker set`, or `record set` with the field's new value, and an entry in a unit's notes is `unit note` |
| `edit` blocks between `<<<<<<< old`, `=======`, `>>>>>>> new` | removed with `edit` |
| `plan new` | removed: `plan.md` is rendered from the stored data after every write; `pass move` to `write` is the one way in (G6) |
| `plan new --form` | removed: the response reports `form` |
| `file new --name`, `--reader`, `--unit` | `worker set` fields `name` and `units`; the file is the `unit.md` of each unit, which exists from the unit's `record add` (section 1.6). For a researcher, `questions/[name]/question.md` |
| `lint` | `validate`; its refusal's reason is `validation_problems` |
| `lint --no-recurse` | removed: no run book nests, and `validate` checks every unit at every depth |
| `publish --to` | `publish` field `plan_mode_file` |
| `check --to` | removed: `publish` records a plan-mode file that already holds the plan's bytes |
| `return` | removed with subplans: nothing is handed back, since a part's units are written into the one run book |
| `approve` | `approve` |
| `handover` | removed: `status` lists the units, the workers, and the documents, and the read commands return each |
| `run start`, `run finish` | unchanged, except that `run start` no longer starts a run in a handed_back run book, since no run book is handed back |
| `run stop --reason` | `run stop` field `why` |
| `log --kind wave-start` | removed: `wave end` opens the next wave, and `run start` opens the first |
| `log --kind wave-end --wave` | `wave end` field `wave` |
| `log --kind spawn --worker --agent-type --agent-id --model --effort` | `worker spawn` fields `worker`, `agent_type`, `agent_id`, `model`, `effort` |
| `log --kind report --worker --first-line` | `worker report` fields `worker`, `first_line` |
| `log --kind check --command --result --detail --story` | `run check` fields `command`, `result`, `detail`, `story` |
| `log --kind question --mark --worker --text` | removed: no command logs a question. `worker report` stores a blocked worker's question. The first design's `run log` command is removed |
| `log --kind answer --text`, `log --kind note --text` | removed with it: a note about a unit's work is `unit note`, and the events of a finish and a stop are `run-finish` and `run-stop` |
| `land --worker` | `unit land` field `unit`: a landing is recorded on the leaf unit, once per unit |
| `land --base --landed --branch` | `unit land` fields `base`, `landed`, `branch` |
| `land --rebase none`, `clean`, `resolved:FILE,...` | `unit land` fields `rebase` and `resolved_files` |

Where today's files sit, against section 1.6.

| today | new design |
| --- | --- |
| `artifacts/readiness.md` | `plan-documents/readiness.md` |
| a design note under `artifacts/` | a document under `plan-documents/`, or a context file of the unit it bears on |
| a worker's output under `artifacts/` | a context file under that unit's `context/` |
| a researcher's answer under `artifacts/` | `questions/[researcher]/answer.md` |
| a handoff note under `artifacts/` | `handoffs/[session].md` |
| `unit-NAME.md` at the top level | `units/[unit]/unit.md`, at the depth the unit's `parent` gives |
| `lane-NAME.md` at the top level | removed as a file: the lane's lines are rendered into the `unit.md` of each leaf the lane's worker holds |
| `agent-NAME.md` at the top level | `questions/[researcher]/question.md` |
| a worker's notes under `## Notes` in its file | the unit's `notes.md` |
| command output sent to the working directory or `/tmp`, with "the run book takes none of it" (`assets/run-book-file.md:20`) | kept output is stored with `log put`, in the unit's `logs/` or the top-level `logs/` |
| `logs/coordinator-log.md` | unchanged |
| `subplans/NAME.runbook/` | removed with subplans: the part is a unit that holds units, at `units/[unit]/units/[unit]/` |

What subplans did, and what does it now. A subplan was a plan for one part of a larger plan, written by its own planner in a run book nested inside the parent's, handed back to the parent, and approved only as part of the root. The concept is removed, with every command, field, stage, reason, and gate that existed only for it. Each row names one thing it did.

| what a subplan did | what does it now | what is lost |
| --- | --- | --- |
| Gave one part of the plan a plan of its own, in a nested run book made by `init --parent` | A unit that holds units, in the one run book (section 3.2). The part's units are records with `parent` set, and the part's files sit in its unit directory | Nothing in what is stored. The part has no `plan.md` of its own: its text is its `unit.md` and the entries of its units |
| Let a planner of its own plan the part | A planning delegate the planner starts. It adds the part's units with `record add` and `parent` in the same run book and stores what it prepared with `context put` or `document put`. The script stores nothing about who cut which unit | The part's planner has no passes, gates, or stage of its own, and its records join the plan's one list. It can read and change every record of the plan, where a subplan's planner opened no file of the plan above |
| Stated the part's edge above, as a goal, owned paths, and edge contracts, and compared the contracts on return | The fields of the unit that holds the part: `makes_true`, `owns`, `provides`, `consumes`. `owns_outside_parent` checks the paths. A contract is one record, so no second statement exists to compare | Nothing |
| Stood in the parent's waves as one unit record, with every unit inside ordered in the subplan's own waves | Nothing stands for the part. `waves` puts every leaf at every depth into one order, and a wait on the part, or stored on it, reaches every leaf under it (section 3.15) | A part's own wave numbering. Two parts' leaves share the run's waves |
| Kept one approval over the whole: `publish` and `approve` refused in a nested run book (G3, `has_parent`) | The one run book has one stage, one `plan.md`, one `publish`, and one `approve` (section 1.4) | Nothing; the two refusals have no case left |
| Made planning wait on a part still being planned: the wait `subplans`, the entry's status `out` or `returned`, and `publish` refused while one read out (G12, `subplans_out`) | The wait `{"on": "delegate", "note": ...}` (section 3.6) | The refusal of `publish` while a part's planner is still out. No wait gates a move. A must-verify record left open for the part does refuse `publish`, as `open_records` |
| Handed the part back: `return`, later `subplan return`, with `no_parent`, `not_at_exit`, and `parent_left_planning` (G13) | Nothing. The delegate's records are in the run book from the call that added them | A moment the script marks as "this part's plan is finished" |
| Closed the returned part: the stage `handed_back`, a closed stage left only by `reopen` (G17), which set the parent's entry back to out | Nothing. The stage is one value for the whole plan, and `approved` is the one closed stage | A part cannot be closed to writes while the rest of the plan is still planned |
| Gave the part a coordinator of its own: the worker role `subplan`, a Roster row, a run of its own started under an approved parent (spec R3), and a Run line for it | Nothing in the script. One run has one sequence of waves. A worker whose `units` names a unit that holds units holds every leaf under it, and the agents it starts are not recorded; each leaf's landing is recorded with `unit land` | A second coordinator's log, its own waves and `wave end`, and its own run state. Section 7, item 1, settles it |
| Recorded its size: the size question `subplans`, asked by the gate from `size` to `gather` | Nothing. Whether a unit is cut into units is decided by reference text and shows in the records | A stored answer to "is this plan cut into parts" before any unit exists |
| Filled the Subplans part of `plan.md`, and a Roster row per subplan | Nothing is rendered for it. `plan.md` states the top-level units, and a held unit's entry is rendered into the `unit.md` of the unit that holds it (sections 9.2 and 9.3), which `held_sha256` covers (section 3.9) | Nothing: `plan.md` states only the part's edge, as the plan above did |
| Had `lint` run each nested run book's own lint, with `--no-recurse` to skip it | One `validate` over the one run book | Nothing |
| Recursed as far down as the spawning tool's depth limit allowed | Units nest to any depth, and no agent need be started to nest one | Nothing |

## 5. Where each decision lands

| decision | where |
| --- | --- |
| one JSON object per call, no batch | 1.1 |
| "record" replaces "line" | `record add`, `record set`, `record drop` |
| a removal ahead of new machinery; no new record of planning progress | section 4's removals; no command stores a step, a loop, or a judge item |
| the script does not instruct; responses are small | 1.2; `next`, `show`, and `handover` removed |
| a worker's instructions name only what a worker runs | a worker runs `unit read`, `unit note`, `context put`, and `log put` under its unit's name, and `context read` for a result it builds on; a researcher runs `worker read` and `answer put`; `unit land` is the coordinator's |
| the script handles reads and writes of the run book | sections 1.5 and 1.6 and the commands of the files machine |
| the stored JSON is the source of every run-book file | section 1.5; sections 3.11, 3.16, 3.17, and 3.20 name the fields, and section 9 maps each template bracket to one |
| files by unit, units that nest, and no nested run book | sections 1.6 and 3.2; section 4's third table says what does each thing the removed concept did |
| a researcher's question and answer in a directory of their own | section 1.6, `questions/[researcher]/`; `answer put` and `answer read` (3.23) |
| the session that works a plan itself gets the plan file | 1.5: it reads the rendered `plan.md`; its unit has a directory like any other, and `unit land`, `unit note`, `context put`, and `log put` are open to it |
| each failure is a specific code | 1.2, 1.3, and each "refused" table; `validate` and `waves` return a `code` per defect |
| G5 G6 G7 G10 G11, move order | the script holds legal moves and gates and no order (3.5); `pass move` is the one way into write |
| entering write with no `plan.md` is refused | overtaken: `plan.md` is rendered from the stored data and always exists, so the gate has nothing to test |
| G9 | `publish` and `approve`, `open_records` with the ids |
| G23 | `record set`, `status_move_made` |
| G3 G12 G13 G17 | closed by removal: no run book has a parent, so each gap has no case left (section 4's third table) |
| G16 G36 | `approve`, one reason per cause, `plan_mode_file_changed` among them; no verdict field |
| G22, with G33 closed | 1.4: in approved, `record`, `plan set`, and `worker set` writes are `stage_closed`; `unit note`, `context put`, `answer put`, `log put`, and `handoff write` are accepted |
| G2 G21 | `reopen`, `run_live`; `unit land`, `run_not_live` |
| G4 | 3.6: one wait, kept by `pass move` |
| G37 | `pass move`, `wait set`, `wait clear`, `reopen`, and `record drop` append no event; section 3 names each command that appends one |
| G26 | 3.11, the `answer` row |
| G27 | the job `asking` marks the asking tool's record; which text a pass reads is reference text |
| G30 | reference text; a reference is a file, readable in any state |
| G18 G20 | `worker spawn`, `paths_overlap` over running and blocked workers, and `attempts_spent` with a reason alone, where only a start after a report of failed counts |
| G1 G19 G31, accepted as they stand | 1.5: no planning progress is stored beyond the stage, the pass, the wait, and the records |
| G14 G25 G34 G38, accepted as they stand | here: a planner an agent started ends at exit with its stage planning, and no stored state marks that end (G14); the script sets no limit on how deep units nest (G25); no wait has a timeout (G34); no counter bounds a cycle of passes (G38) |
| G8 | 3.7 and 3.5: after approval, `reopen` enters settle, and `pass move` to `align` is legal from any pass |
| G15 | 3.10: `approve` reads no verdict and appends no event |
| G24 G27 G28 G29 G30 G32 G35 | reference text, at the sections of `references.md` that `decisions.md` names |
| the two example plans and `assets/readiness-file.md` deleted | no command reads them |
| the new instruction files | no command; an agent reads each with its own file tool |
| `adopt` removed | section 4; `state_missing` is a plain refusal |
| a worker landing twice across a re-run | the limit moved from the worker's name to the unit: a unit takes one landing, kept across a `reopen`, and a worker given another unit lands again (`unit land`, `already_landed`) |
| the script keeps the run book's organization consistent | section 1.6: one tree, and no field that names a path inside the run book (1.1) |
| the top-level `artifacts/` becomes `plan-documents/`, free text allowed | 1.6; `document put` and `document read` (3.19) |
| each unit has a directory of its own, with its own `context/` | 1.6; `record add` (3.11), `context put` (3.23) |
| a result handed on goes in the unit's `context/`, raw output in `logs/` | 1.5's table of free files; `context put` and `log put` (3.23) |
| a planning delegate is never a worker | 3.17 and 1.6: no `worker set`, no directory; what is kept is a document or a unit's context file |
| no command returns rendered Markdown | 1.5; `document read` refuses `readiness.md` |
| the log holds spawns, reports, landings, and checks | 1.5 lists the events; no command appends a question, an answer, or a note |
| a question asked during a run is kept in the coordinator's final report and a `unit note` | 1.5; the script stores no answer beside a blocked worker's question |
| a contract that changes during a run stops the run for a reopen and a new approval | 1.4; `record set` is `stage_closed`, and `reopen` is `run_live` until `run stop` |

Three lines of the brief are replaced by the later constraint that the script does not instruct. A refusal prints a reason and no text saying what to run next. The script lists no move order and suggests no move. `next` prints no reference text, since `next` is gone.

## 6. Choices weighed

Each row gives what was live, what was chosen, and what the choice costs.

| choice | options | chosen | gains, and gives up |
| --- | --- | --- | --- |
| how the JSON travels | a quoted argument; standard input; a file | standard input, with `--from FILE` beside it | A heredoc with a quoted delimiter needs no shell escaping, so an apostrophe in prose is safe, and the person reads the object laid out. It gives up one-line calls for small reads. Undoing it costs a change to the input reader and to every reference's template. |
| where the run book's path goes | a JSON field; a flag | the flag `--runbook` | Commands without data stay without input, and the object holds only what changes from call to call. It gives up "everything is in the JSON". |
| the source of `plan.md` and the worker files | agents write Markdown; the script renders stored JSON | rendered | An agent writes facts, the script writes every fixed word, and the checks of template text have nothing left to check. It gives up free layout: a plan can hold only what a field holds. Undoing it costs the renderer and every field table. |
| where a unit's and a contract's plan text lives | in plan sections; on the record | on the record | One object holds everything about a unit, so the plan, the worker file, and the waves cannot disagree. It gives up small records. |
| changing stored text | exact-text edits; setting a field whole | setting the field | No edit can miss or match twice. It gives up changing one phrase of a long field without resending the field. |
| a unit's notes | an edit of its file; an appended note | `unit note` | An agent sends one string, and every stage accepts it. The notes are a list, so no agent can rewrite an earlier note. |
| a document's, a context file's, and an answer's content | a JSON string field; content below the object | the object on line 1, a blank line, then the content | Nobody hand-escapes a document into one JSON string. `document put`, `context put`, and `answer put` are the three commands whose input is more than JSON. |
| the handoff note | a free text file; stored fields | stored fields | It follows the same rule as the plan. It adds two commands. |
| reading the plan | one read per section; one read for the whole | `plan read` returns the whole | No command has optional data. A reader who wants one section receives all of them. |
| a status move's extra data | flat fields per status; one command per move; one nested object named for what it records | the nested object (`confirmed_by`, `known`, `decision`, `commit`) | The reader sees the record the move creates. It gives up flat objects. One command per move would add nine commands. |
| the assumed-to-must-verify conversion | keep `record set` with `check` on an assumed record; remove it | removed | No field changes a record's kind. It gives up one call: the planner drops and adds. |
| the wait | a field of `pass move`; its own commands | `wait set` and `wait clear` | A move leaves the wait alone (G4), and a stay stops being a move. It adds two commands. |
| the reopen | a field of `pass move`; its own command | `reopen` | The act that leaves a closed stage has one name and its own refusals. It adds one command. |
| `check` | keep; fold into `publish` | folded | One command reaches published. It gives up comparing without recording. |
| `handover` | keep; remove | removed | `status` and the read commands carry what it printed. It gives up one call that printed the planning summary and every design note together. |
| the `log` command | one command with a kind and conditional fields; one command per event | `worker spawn`, `worker report`, `wave end`, `run check` | Each object has fixed fields. It gives up one name for "write to the log". |
| `wave-start` | keep; remove | removed | One fewer call per wave. The log loses the moment a wave's setup began where that differs from the wave before it ending. |
| size records | several per question; one | one per question (`size_exists`) | A reference routes on one answer. It gives up a history of changed answers. |
| `open` on an existing run book | refuse; return it | returns it with `created` false | A resumed session gets its path from the same call. It gives up a signal that the name was taken by other work. |
| `tools` in a closed stage | allow a repository alone; refuse | refused | No write passes a closed stage but the ones section 1.4 names. A repository first met during the run needs a reopen. |
| exit codes | 0 to 4; 0 to 3 | 0 to 3 | The reason names the cause, and the code names whose move it is. It gives up a code of its own for a missing state. |
| how fine the plan's data is | one field per fact; one text field per section | one field per fact | An agent writes facts and the script writes every fixed word, so two plans of one form differ only in their facts. It gives up an inner layout the agent chooses. Undoing it costs the field tables and section 9. |
| rendered Markdown in a response | a command that prints a rendered file; none | none | Agents read the compact JSON through `plan read`, `unit read`, `worker read`, `record list`, and `status`. It gives up working a plan from its text through the script; a person and a path-taking tool read the file itself. |
| free text | keep it, by command; turn every document into records | kept: documents, context files, and answers | A design note and a researcher's answer have no template to fill. It keeps three commands whose input is more than JSON. |
| how a reference reaches an agent | a command that prints it; the agent's own file tool | the file tool | The script prints no instruction file, and one command and one reason go. It gives up a script-resolved name: each reference that sends an agent on must hold a path, and the rendered Run line carries the references directory. |
| questions, answers, and notes in the log | a logging command; none | none | The log holds only what a gate reads or a move writes, and one command goes. It gives up a stored answer: a blocked worker's question stays in `status`, and an answer that binds a unit's work is kept only where somebody writes it as a `unit note`. |
| who decides a file's path | the caller, by a path field; the script, from names | the script | Section 1.6 is the only place a path is decided, so every run book has one shape. It gives up placing a file anywhere else in the run book. Undoing it costs a path field on each put command and the layout checks of section 8. |
| the free-file commands | one command with a `kind` field and fields that depend on it; one command per kind | `document put`, `context put`, `answer put`, `log put` | Each object has fixed fields, and the command's noun is the kind's name. It adds three commands to the first design's one, and gives up one name for "store a file". |
| what the run book's files are filed under | the worker that wrote them; the unit they are about | the unit: `units/[unit]/` | A unit outlives its agent, so a fresh agent finds the earlier one's notes, context, logs, and landing through the unit's name, and a worker that holds several units leaves each unit its own. It gives up one directory per agent: what one agent wrote across several units is found only through the log's events. Undoing it costs the tree, the field `unit` on six commands, and section 9.3. |
| what stays keyed by the running agent | everything by unit; a spawn, a report, the attempt count, and the overlap check by worker | those four by worker | Each is a fact about one started agent, and a worker that holds a unit with units has one spawn for all its leaves. It keeps two keys in the run: a caller names a worker to `worker spawn` and `worker report` and a unit to `unit land`. |
| how a held unit is named | a name qualified by its ancestors, such as `meter-colours/palette`; its bare name, unique in the run book, with `parent` on its record | the bare name | Every field that names a unit keeps its form at every depth, a unit moves under another without any reference to it changing, and no name holds a slash. It gives up two units of one name under different parents. Undoing it changes the id rule and every field that names a unit. |
| what orders the units of a tree | waves inside each unit that holds units, with that unit as one member above; one order over the leaves | one order over the leaves | One run counts one sequence of waves, and `wave end`, `plan.waves`, and the Roster read one stored order. It gives up a part's own wave numbering and a wave that names a part as one member. Undoing it adds a stored order and a wave counter per unit that holds units. |
| the owned paths of a unit that holds units | computed as what its units own; stated on the record and checked against its units | stated and checked (`owns_outside_parent`) | A part's paths are fixed before it is cut, so two delegates that cut two parts at once each have a boundary `validate` holds them to. It gives up a parent's list that is right by construction: a held unit that needs one more file needs the parent's list changed first. Undoing it removes one `validate` code. |
| what is stored about who cuts a unit into units | a status on the unit, set while its planner is out; nothing | nothing | A delegate's units are records like any other from the call that adds them, and no stage, entry, or hand-off exists for them. It gives up a refusal of `publish` while a part is still being cut. Section 7, item 2, settles it. |
| changing a unit's `parent` | refuse it, so a regrouping drops and adds; move the directory | moved | A planner groups units it already wrote under a new unit with one `record set` each, and their notes and context files travel with them. It makes `record set` the one record command that moves files, and adds the reason `parent_cycle`. |
| a landing's key | the worker, once; the unit, once; the unit, once per run | the unit, once | A unit is one commit, so one landing says it is done, in this run and after a reopen, and nothing counts runs. It gives up landing the same unit again after a reopen: redone work is a new unit. Section 7, item 4, settles it. |
| a researcher's place | a unit like any other; a directory under `questions/`, keyed by its Roster name | `questions/[researcher]/` | A researcher owns no path and makes no commit, so it is in no wave of leaves and no check on units meets it. It keeps one kind of file keyed by a worker's name: a researcher set under a new name starts with no answer. |
| the name of a researcher's answer | a field of the worker; fixed | fixed as `answer.md` | One field and one reserved name go, and `answer put` takes the worker's name alone. It gives up an answer in another format: a data file goes to the consuming unit's `context/`. |
| what `context/` holds | results of the run alone; also what a planner prepares for the unit | both | One command and one directory answer "what bears on this unit", for the planner before the run and the agent during it. It gives up telling the two apart by place, and a prepared file is not covered by the approved hash. Section 7, item 3, settles it. |
| where a unit's raw output sits | one top-level `logs/` with a part per unit; `logs/` inside each unit's directory | inside the unit's directory | Everything about one unit is one directory, which `record drop` can test and a person can copy whole. It gives up one directory that holds all raw output: reading every log means reading `logs/` and each unit's `logs/`. Undoing it moves one row of the tree. |
| how a log's content arrives | content below the object; a `source` path the script copies | `source` | A command wrote the output to a file already, and the call stays one readable JSON object whatever the output's size. It gives up capturing a command's output straight from a pipe, and it is the one free-file command that reads a path. |
| reading a log back | a `log read` command; the path in `file` | the path | Raw output goes to a person or to a tool that takes a path. It gives up a script-mediated read, so a log is the one file an agent opens by path. |
| where a unit's notes sit | a section of its file; a file of their own | `notes.md` | `unit.md` holds only what planning stored, so it stays as it was approved while notes arrive during the run. It adds one rendered file per unit that has a note. |
| where a handoff note sits | in `plan-documents/`; in a directory of its own | `handoffs/[session].md` | `plan-documents/` holds only what planning produced, and a note's path follows from its session's name, so the plan field that named the note's file goes. It adds one top-level directory. |
| `record drop` on a unit with notes, context files, logs, or a landing | remove them with the unit; refuse | refused as `unit_has_files` | No call deletes a result another unit may read. It gives up dropping such a unit at all: it stays in the plan. `worker drop` no longer meets the case, since a worker of role `worker` or `integrator` has no files; `worker_has_files` stays for a researcher with an answer. |
| leaving the exit pass backward | through `align` alone; a move from `exit` to `settle` | `exit` to `settle`, ungated | A planner whom `publish` refuses for an open record reaches settle in one move, as a published plan already can, and from there gather, ask, or write by their gates. It gives up an exit pass that is left only forward or to the start. Undoing it removes one row of section 3.5. |
| a line made for one unit alone | route it into `known_in_advance` and `settle`; a list of labelled lines on the unit record | `further`, a list of `{"label", "text"}` | A filled unit file holds three such lines, each a procedure the worker must follow, and `settle` tells a worker the opposite: that the matter is its own to decide. It gives up "the script writes every fixed word" for these lines: a label is the agent's word, two plans can label one thing two ways, and `validate` cannot require the field. Undoing it removes one field. |
| a worker whose leaves span waves | allow any span; refuse a span; allow a span whose later leaves wait only on the worker's own | the third, checked as `worker_waits_on_other` | A worker is spawned once and reports once, so a lane may carry a chain of its own units through several waves, and no leaf is worked ahead of another agent's landing. It gives up one worker that picks up again after another worker lands: that work needs a second worker. It adds one code. |
| the name of the command that checks the stored data | `lint`; `validate` | `validate` | An agent told to run lint may run a repository's linter or its tests, and `validate` names no tool a repository holds. It gives up today's name, and the reason becomes `validation_problems`; the `code` of each defect is unchanged. |
| empty directories | create the whole tree at `open`; create a directory with its first file | with its first file | A listing shows only what exists, and the tree is still a function of the calls. It gives up a fixed skeleton a person sees before any work. |

## 7. For the user

Every choice this section held is answered, and the contract above is written with each answer; section 6 carries each choice with its price. Where a session that works the plan itself puts a result it hands on is answered by the layout: its unit has a `context/` like any other.

1. **A part of the plan gets no coordinator of its own.** One run has one sequence of waves and one coordinator. A worker may hold a unit that holds units, and then carries out every leaf under it, starting agents of its own that the script does not record.
2. **The script does not know that a unit is still being cut into units.** A planning delegate's units are records like any other, and a `delegate` wait names what planning waits on. Nothing refuses `publish` while the delegate is still out.
3. **`context/` holds what a planner prepares as well as what the run produces.** One directory serves both, written by `context put` in every stage, so a prepared file can change after approval.
4. **A unit does not land again after a reopen.** A unit takes one landing for good, and work that redoes it after a reopen is a new unit.
5. **`plan.md` states the top-level units alone.** A held unit is stated in the `unit.md` of the unit that holds it, and approval covers held units through `held_sha256`, the hash `publish` records over those files (sections 3.9, 3.10, 9.2, and 9.3).
6. **A session that works a plan itself records no landing while its commit waits on a branch for a person's merge.** `unit land` takes only a commit on the trunk and is refused once the run reads done, so the session finishes its run, and the unit reads as not landed from then on.
7. **A start after a question does not count as one of a worker's two starts.** A worker that reports `blocked:` has ended, and the fresh agent that takes the answer starts at the same attempt. Only a start after a report of `failed` raises the count (section 3.27).
8. **The log keeps every event a command of the run writes:** `run-start`, `spawn`, `report`, `landed`, `wave-end`, `check`, `run-finish`, and `run-stop` (section 1.5).

## 8. What the build starts from

Checks written first, each with where its expected result comes from:

1. For every command of section 2 marked "data: no", a call with text on standard input behaves as a call without. Source: section 1.1.
2. For every data-carrying command, an object with one extra field returns `field_unknown` with exit 2 and leaves `state.json` byte for byte as it was. Source: sections 1.1 and 1.2.
3. Every refusal in section 3 is reachable, returns its named fields and exit code, and leaves the state unchanged. Source: each "refused" table, row by row.
4. No response of any command holds a string field other than the ones section 3 lists. Source: section 1.2. This check fails where a builder adds advice to a response.
5. Each cell of section 1.4. Source: that table.
6. One fixed sequence of calls, holding every command that creates a file, run against two empty run books under different homes, yields the same list of relative paths. Source: the tree of section 1.6. This check fails where a path depends on anything but the names in the calls.
7. After that sequence, the list of relative paths equals the tree of section 1.6 with the sequence's names filled in, and holds no empty directory. Source: section 1.6, written out by hand for the sequence's names.
8. For every command that takes a `name`, a `unit`, a `worker`, or a `session`, the values `..`, `a/b`, and `.hidden` return `field_invalid` and leave the run book's file list as it was. Source: the name patterns of section 1.6.
9. A file placed in the run book by hand appears in no response of `status`, `unit read`, or `worker read`. Source: section 1.6, "Nothing else".
10. For each template of section 9, a run book whose every field holds a marker string renders files in which each marker stands at the bracket its row names. Source: section 9, row by row. This check fails where a bracket has no field or a field fills the wrong line.
11. Three units added as `meter-colours`, then `palette` with `parent` `meter-colours`, then `swatch` with `parent` `palette`, followed by a `unit note`, a `context put`, and a `log put` naming `swatch`, yield exactly the four files `unit.md`, `notes.md`, `context/[name]`, and `logs/[name]` under `units/meter-colours/units/palette/units/swatch/`. Source: section 1.6, "A unit's directory", written out by hand. This check fails where a builder flattens the tree or qualifies a name.
12. Two run books reach the same records by different routes: one adds `palette` with `parent` set, the other adds it top-level and sets `parent` afterwards, each with a note and a context file. Their lists of relative paths are equal. Source: section 1.6, "Moving". This check fails where a move leaves a file behind.
13. A `unit note` is written for a unit, the worker that held the unit is dropped, and a worker of another name is set on it. `unit read` then returns the note, and its `worker` names the new worker. Source: section 3.3. This check fails where anything a unit's agent wrote is stored under a worker's name.
14. For one tree of units, `waves` returns the order it returns for the same leaves stored top-level, each with its own `waits` and those of its former ancestors written out. Source: section 3.15, computed by hand for the tree. This check fails where a wait stored on a unit that holds units is not carried to its leaves.
15. After the sequence of check 6, every path in the run book, and every path in any response, has as its first directory one of `plan-documents/`, `units/`, `questions/`, `handoffs/`, and `logs/`. Source: section 1.6. This check fails where a directory of an earlier layout survives in the build.

One question resolves only by running it.

- Question: does the harness's shell tool refuse or cut a call whose heredoc carries a large input?
- What is known: in this session a quoted heredoc of 142 bytes holding quotes, an apostrophe, `$`, `*`, `[`, and `?` reached a Python reader unchanged (`/tmp/rbdesign/echo_json.py`), and inputs of 10 KB, 100 KB, and 1 MB piped to the same reader parsed whole (`/tmp/rbdesign/big_json.py`). Neither run sent a large heredoc through the shell tool itself. Today's skill text provides for a refusal: "Where the harness refuses a `put` or `edit` call that carries a heredoc, write the content to a file under `/tmp` with your file-writing tool and pass `--from [that file]` in place of stdin" (`skills/runbook/SKILL.md:49`).
- Prediction: a `plan set` heredoc of 20 KB passes [?].
- Observation that separates the answers: the byte count the reader reports against the count sent, at 5 KB, 20 KB, and 60 KB, once in plan mode and once outside it.
- Budget: six shell calls.
- Stop: at the first size that is refused or cut, or after the six calls.
- If large heredocs pass: references use the heredoc for every call. If they fail above a size: references send larger inputs through `--from FILE`, which this design already holds, and the contract stands unchanged.

## 9. Every template bracket, and what fills it

Each table walks one template under `skills/runbook/assets/` in line order. "Line" is the line of the template file. A row names the stored field that fills the bracket, or says "computed" with what the script computes it from. A record's field is written with its kind, a plan field with `plan.`, a worker's field with `worker.`. In a row about a unit, `worker.` is the worker that holds the unit (section 3.2). A row that reads "nothing" names template lines the script renders nothing from. Every bracket of the six templates has a row, and none is left to the caller.

The check changed four things in the field tables. The decision record gained `where` (`assets/plan-brief.md:78`). The worker's `early_start` became two facts, since the lane entry and the lane body each have a line for it with a different reader (`assets/lane-block.md:24`, `:42`). `commit_rule` is required only without a lane, since the lane body has no bracket for it (`assets/lane-block.md:43`). `plan.sessions` lost `note`, since the handoff note's path is derived.

One unit field fills no bracket: `further` holds lines the templates have no line for, and section 3.11 says where they render.

One sentence keeps several brackets in one field: the story sentence of Target outcomes has four brackets and one field, `text`, so the words "As a", "I want", and "so that" are the agent's there.

### 9.1 `plan-lean.md`

| line | bracket | filled from |
| --- | --- | --- |
| 12 | the title | `plan.title` |
| 14 | Goal | `plan.goal` |
| 20 | root | computed: the first recorded repository's root; where none is recorded, `directory` of `open` |
| 21 | branch | `plan.branch` |
| 22 | the run book's path | computed |
| 23 | the CLI prefix | computed: the script's own absolute path |
| 24 | each term | `plan.glossary[]`: `term`, `meaning` |
| 28 | person and role; situation; what they want; so that | story `text`, the sentence whole, after the story's id, computed, which `run check` takes |
| 29 | Done when | story `done_when` |
| 33 | the entries, or the None line | computed: one entry per contract record; with none, `plan.contracts_none` |
| 35 | contract name; path; stays or becomes; relied on by | contract `name`, `declared_in`, `change`, `relied_on_by` |
| 37, 38 | language; the statement | contract `language`, `statement` |
| 47 | path; symbol; change | unit `edits[]`: `path`, `symbol`, `change` |
| 49 | known in advance | unit `known_in_advance` |
| 50 | test first | unit `test_first` |
| 51 | check | unit `check` |
| 52 | commit | unit `commit` |
| 56 | Constraints | `plan.constraints` |
| 60 | before the work | `plan.tooling[]`: `command`, `result`, `date` |
| 61 | one bullet per Done when | story `check`: `command`, `result`, `false_pass` |
| 62 | the suite | `plan.suite`: `command`, `result` |
| 63 | checks left to a person | `plan.person_checks[]`: `steps`, `result` |

### 9.2 `plan-brief.md`

| line | bracket | filled from |
| --- | --- | --- |
| 34 | the title | `plan.title` |
| 36 | Goal | `plan.goal` |
| 38 | the Run line | computed, with the same words whatever `worked_by` reads: "Run: read `[the absolute path of the skill's references directory]/hand-over.md` and follow it before any edit." |
| 40 | Shape | computed: the counts of leaf units and waves from the stored order, `worked_by`, and the isolation, repos, and sessions size records |
| 44 | the run book's path | computed |
| 45 | the CLI prefix | computed: the script's own absolute path |
| 46 | keep the next two lines | computed: `worked_by` is `coordinator` |
| 49 | each term; the root; the trunk and its commit at planning | `plan.glossary[]`; computed: the recorded repository's `root`, `trunk`, and `base_sha` |
| 53 | the story sentence's four brackets | story `text`, the sentence whole, after the story's id, computed |
| 54 | Done when | story `done_when` |
| 56 | early stops; the starting state | `plan.early_stops`; `plan.starting_state` |
| 60 | Perspective | `plan.perspective` |
| 64 | Task | `plan.task` |
| 68 | keep this part | computed: `plan.read_first` holds an entry |
| 70 | each document | `plan.read_first[]`: `document`, `sections` |
| 74 | keep this part | computed: a decision record exists |
| 78 | a settled choice; said, shown, or inferred, with where | decision `text`; decision `source` and `where` |
| 82 | keep this part | computed: `plan.amendments` holds an entry |
| 84 | each departure | `plan.amendments[]` |
| 88 | keep this part | computed: three or more unit records |
| 92 | one row per unit | computed: one row per top-level unit, in the order of line 172: its name; its `owns`; and its wave in the stored order, or for a unit that holds units the first and last wave of the leaves under it. A held unit has no row here; it is stated in the `unit.md` of the unit that holds it (section 9.3) |
| 93 | one row per module left alone | `plan.unchanged_modules[]`: `name`, `path` |
| 96 | one row per provider and consumer pair | computed: the leaves' `provides` and `consumes`, with contract `name` and `data` |
| 101 | the entries, or the None line | computed: one entry per contract record; with none, `plan.contracts_none` |
| 103 | contract name | contract `name` |
| 105 | owner | contract `declared_in`; computed: the leaf whose `owns` holds that file |
| 106 | consumers | computed: each leaf whose `consumes` names the contract |
| 107 | status | contract `status`, and `open_detail` where open |
| 109, 110 | language; the statement | contract `language`, `statement` |
| 113 to 124 | the part these lines hold, and its row at line 21 | nothing: the part is never rendered (section 4's third table) |
| 128 | keep this part | computed: `worked_by` is `coordinator` |
| 134 | the coordinator's agent type; who it reports to | `plan.coordinator_agent_type`; computed: the advisor |
| 135 | name; role; work; type, model, effort | `worker.name`, `worker.role`, `worker.work`, `worker.agent_type`, `worker.model`, `worker.effort` |
| 135 | owns; wave; run-book file | computed: `worker.lane`, else its `units`, else its `question`; the earliest wave, in the stored order, of the leaves it holds, or `worker.wave`; the `unit.md` of each unit its `units` names, or for a researcher its `question.md` |
| 136 | the row | nothing: no such row is rendered |
| 140 | Shared conventions | `plan.conventions[]` |
| 144 | the sentence kept only for the part of lines 113 to 124 | nothing |
| 148 | wave number; its members | computed: the stored order, whose members are leaves |
| 150 | before | `plan.waves[].before` |
| 151 | create | `plan.waves[].create` |
| 152 | start | computed: the wave's workers, and the isolation size answer |
| 154 | ends when | `plan.waves[].ends_when` |
| 160 | event; sender; receiver; what it holds | `plan.messages[]`: `event`, `from`, `to`, `holds` |
| 167 | each further kind | `plan.escalation_kinds[]` |
| 172 | the waves, then one entry per unit | computed: the stored order of leaves, then one entry per top-level unit, by the earliest wave of the leaves under each, then by name. A held unit's entry, in the form of lines 174 to 182, is rendered into the `unit.md` of the unit that holds it, its held units in that same order (section 9.3). `held_sha256` (section 3.9) takes the files it covers in a walk from each top-level unit, in this order: a unit that holds units gives its own `unit.md`, then its held units are walked in this order |
| 174 | unit name; wave | computed: the unit's name; its wave, or for a unit that holds units the first and last wave of the leaves under it |
| 176 | worker | computed: the worker that holds the unit; none where no worker does |
| 177 | makes true | unit `makes_true` |
| 178 | owns | unit `owns` |
| 179, 180 | provides; consumes | unit `provides`, `consumes` |
| 181 | waits on | unit `waits[]`: `unit`, `needs` |
| 182 | run-book file | computed: the unit's `unit.md` |
| 184 | only where isolation names a mechanism | computed: lane entries (section 9.4) for each worker with `lane` |
| 185 | only where `worked_by` is `coordinator` | computed: the finish block (section 9.4) |
| 186 | only where repos counts two or more | computed: a repository block (section 9.5) per entry of `plan.repositories` |
| 187 | only where sessions names a handoff | computed: `plan.sessions[]`: `name`, `units` |
| 191, 193 | one bullet per check | `plan.tooling[]`: `command`, `result`, `date` |
| 197 | Constraints | `plan.constraints` |
| 201 | Invitations | `plan.invitations` |
| 205 | one bullet per Done when | story `check`: `command`, `result`, `false_pass` |
| 206 | the suite | `plan.suite`: `command`, `result` |
| 207 | checks left to a person | `plan.person_checks[]`: `steps`, `result` |
| 209 to 225 | the two Run line forms these lines hold, and their brackets | nothing beyond line 38's sentence, which replaces both |
| 226 to 239 | the two Run line forms these lines hold | nothing: no run book has a parent |

### 9.3 `run-book-file.md`

The script renders this template into `units/[unit]/unit.md` for every unit record, and into `questions/[researcher]/question.md` for every researcher. What follows the header depends on the reader:

| file | what follows the header |
| --- | --- |
| a leaf's `unit.md`, held by a worker without `lane` | the unit body, lines 30 to 44 |
| a leaf's `unit.md`, held by a worker with `lane` | the lane body of `lane-block.md`, lines 35 to 56, with this unit alone under Work |
| a leaf's `unit.md`, held by no worker | lines 30 and 37 to 44; lines 31 to 33 are left out, since their fields are a worker's |
| the `unit.md` of a unit that holds units | line 30, then one entry per unit it holds, in the form and order of `plan-brief.md` lines 172 to 182 (section 9.2), since `plan.md` states top-level units alone; `publish` covers this file with `held_sha256` (section 3.9) |
| a researcher's `question.md` | the researcher body, lines 52 to 55 |

No file closes with a Notes heading: a unit's notes are rendered into its `notes.md`.

| line | bracket | filled from |
| --- | --- | --- |
| 14 | reader; what it builds or answers | for a unit: unit `name`; `worker.summary`, or unit `changes` where no worker holds the unit. For a researcher: `worker.name`; `worker.summary` |
| 16 | reader | computed: the name of the worker that holds the unit; where none does, the name of the session of `plan.sessions` that holds it; where neither does, the line is left out. For a researcher: `worker.name` |
| 18 | the plan's path; the contract names; the run book's path | computed; computed: the contracts the unit provides or consumes; computed |
| 19 | the run book's path | computed |
| 21 | the run book's path; this file's name | computed; computed: the unit's name, which `unit note` takes. The line is left out of a `question.md` |
| 22 | each angle-bracketed placeholder | computed: the placeholders the rendered body holds, or none |
| 30 | owns | unit `owns` |
| 31 | the check; what the hook runs | `worker.checks`: `command`, `result`; `worker.hook_runs` |
| 32 | the trunk; the commit rule | computed: the recorded repository's `trunk`; `worker.commit_rule` |
| 37 | unit name | unit `name` |
| 40 | one behavior per line | unit `behaviors[]` |
| 41 | owes | unit `owes` |
| 42 | known in advance | unit `known_in_advance` |
| 43 | delegates | unit `delegates` |
| 44 | yours to settle | unit `settle` |
| 52 | question | `worker.question` |
| 53 | the answer file's name; the run book's path | computed: `answer.md`; computed |
| 54 | consumed by | `worker.consumed_by` |

### 9.4 `lane-block.md`

| line | bracket | filled from |
| --- | --- | --- |
| 14 | lane name; wave | `worker.lane`; computed: the earliest wave of the leaves it holds |
| 16 | worker | `worker.name` |
| 17 | units | `worker.units` |
| 19 | one line per unit | computed: `name` and `makes_true` of each leaf it holds |
| 20 | owns | computed: the `owns` of the leaves it holds |
| 21, 22 | provides; consumes | computed: the `provides` and `consumes` of the leaves it holds |
| 23 | waits on | computed: the `waits[]` that bind the leaves it holds (section 3.15), each named by the lane that holds the awaited leaf, with `needs` |
| 24 | early start, for the coordinator | `worker.early_start.wave` |
| 25 | base | `worker.base` |
| 26 | workspace | `worker.workspace[]` |
| 27 | run-book file | computed: the `unit.md` of each unit `worker.units` names |
| 35 | provisioning | `worker.provisioning` |
| 36 | owns | unit `owns`: lines 35 to 56 are rendered into the `unit.md` of each leaf the lane's worker holds (section 9.3) |
| 37 | what provides isolation, and its rules | `worker.isolation_rules` |
| 38 | the check; what the hook runs | `worker.checks`: `command`, `result`; `worker.hook_runs` |
| 40 | skills | `worker.skills` |
| 41 | delegates | `worker.delegates` |
| 42 | early start, for the worker | `worker.early_start.sync` |
| 43 | the trunk; the landing steps | computed: the recorded repository's `trunk`; `worker.landing_steps` |
| 48, 50 | each unit; unit name | computed: the one unit whose `unit.md` this is |
| 53 | one behavior per line | unit `behaviors[]` |
| 54 | owes | unit `owes` |
| 55 | known in advance | unit `known_in_advance` |
| 56 | yours to settle | unit `settle` |
| 67 | on the trunk | `plan.finish.on_trunk` |
| 68 | simplify | `plan.finish.simplify` |
| 69 | suites | `plan.finish.suites[]`: `command`, `result` |
| 70 | outcomes | computed: each story `check`: `command`, `result` |

### 9.5 `repo-block.md`

| line | bracket | filled from |
| --- | --- | --- |
| 10 | name | `plan.repositories[].name` |
| 12 | root | `plan.repositories[].root`, which names a recorded repository |
| 13 | trunk, and the trunk commit at planning | computed: that repository's `trunk` and `base_sha` |
| 14 | ships | `plan.repositories[].ships` |
| 15 | provides | computed: each contract a unit of this repository provides and a unit of another consumes |
| 16 | consumes, and how the other side's change reaches it | computed: each contract a unit of this repository consumes and a unit of another provides; `plan.repositories[].reaches` |
| 17 | rules | `plan.repositories[].rules` |
| 18 | checks | `plan.repositories[].checks[]`: `command`, `result`, `date` |
| 19 | workers | computed: each worker whose every held leaf has this `repository` |
| 21 | work | computed: the entries of the units whose `repository` is this one, in wave order |

### 9.6 `handoff-note.md`

The script renders this template into `handoffs/[session].md`.

| line | bracket | filled from |
| --- | --- | --- |
| 10 | the session part's name; the date | handoff `session`; computed: the date of the write |
| 12 | the plan's path; the part the next session starts at | computed; handoff `starts_at` |
| 13 | the run object | computed: the run's state and wave |
| 14 | landed | handoff `landed[]`: `sha`, `subject`, `base` |
| 15 | state | handoff `state` |
| 16 | waiting on | handoff `waiting_on` |
| 17 | learned | handoff `learned[]` |
| 18 | changed | handoff `changed[]` |
| 19 | open | handoff `open[]` |
| 20 | first step | handoff `first_step` |

### 9.7 Fixed words the templates must change

The script writes each template's fixed words, and these lines name a command or a place this design removes. Whoever rewrites the templates changes them; no field is involved.

| template and line | what its fixed words name | what stands there now |
| --- | --- | --- |
| `plan-lean.md:22`, `plan-brief.md:44` | `runbook read`, `runbook put`, `runbook edit`; design notes under `artifacts/`; one file per worker | `plan read` and `plan set`; documents under `plan-documents/`; one directory per unit under `units/`, and one per researcher under `questions/` |
| `plan-lean.md:28`, `plan-brief.md:53` | a story sentence with no id | the story's id ahead of the sentence, so a session that works from `plan.md` has the id `run check` takes |
| `plan-brief.md:21`, `:113` to `:124`, `:136`, `:144`, `:226` to `:239` | a part of the plan, a Roster row, a sentence, and two Run line forms, each for a run book with a parent | removed from the template (section 4's third table) |
| `plan-brief.md:47` | events recorded with `runbook log` and `runbook land` | the commands of section 1.5's event list |
| `plan-brief.md:48`, `:209` to `:225`, and the Run line of `plan-lean.md` | `runbook handover`, and two Run lines of several sentences each | one Run line for every plan: "Run: read `[the absolute path of the skill's references directory]/hand-over.md` and follow it before any edit." |
| `plan-brief.md:148`, `:172` | a wave that names the units in it or a part it runs | a wave names leaves alone |
| `plan-brief.md:182` | a file named `unit-`, the unit's name, then `.md` | the unit's `unit.md` |
| `run-book-file.md:3` | one file per worker and researcher, its body chosen by a name prefix | one `unit.md` per unit and one `question.md` per researcher, its body chosen as section 9.3 says |
| `run-book-file.md:18` | `runbook read --file plan.md --section` | `unit read`, which returns those plan parts |
| `run-book-file.md:19` | every other worker's file left unopened | every other unit's directory left unopened, apart from a context file read with `context read` |
| `run-book-file.md:20` | output kept out of the run book | `log put` under the unit's name |
| `run-book-file.md:21`, and each closing `## Notes` | notes added through `runbook edit` under `## Notes` | `unit note`, rendered into `notes.md`; the closing heading goes |
| `run-book-file.md:30` to `:44` | no line for a unit that holds units | one entry per held unit, in the form of `plan-brief.md` lines 172 to 182 (section 9.3) |
| `run-book-file.md:53` | `artifacts/[name]` through `runbook put --output` | `answer put` with the researcher's own name, written to `answer.md` |
| `lane-block.md:7`, `:27` | the lane's file as `lane-`, its name, then `.md` | no lane file: the `unit.md` of each leaf the lane's worker holds |
| `lane-block.md:43`, `:44` | one landing and one `landed` line for the whole lane | one commit and one `landed` line per leaf the lane holds |
| `lane-block.md:66`, `:70`, `:71` | `runbook land`, `runbook log --kind check` | `unit land`, `run check` |
