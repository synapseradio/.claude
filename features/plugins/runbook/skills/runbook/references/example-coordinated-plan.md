# Example: a coordinated plan

Three features that would each have edited one render file in turn. The size pass answered several units; fixing three contracts took every feature's logic out of the render file, which left one hotspot for one integrator. The plan runs as three waves: a contracts unit alone, three module lanes at once with a researcher beside them, then the integrator. The machine had a pre-commit hook that type-checks and a `make` file. The session's agent list held `runbook:work-coordinator`. The run-book home was set to `/work/term-app-notes/{plan}.runbook`, so `runbook.py init --plan-name usage-meter` created the run book at `/work/term-app-notes/usage-meter.runbook/`.

The plan holds what the coordinator acts on and what every agent shares. Each worker's material sits in the run book beside `plan.md`, one file per reader, so `runbook.py status` reports `worked_by` as `coordinator`. To stay short, this example writes one lane entry and one lane file in full and elides the others, and leaves out Tooling, Invitations, Verification, and the Roster's work column. A real plan writes every entry and every file whole.

**Example 2:**

Input: "Plan the usage meter work: a colour per category, light and dark palettes, and a setting to pick one. Get as much of it as possible running at once."

Output, the plan at `/work/term-app-notes/usage-meter.runbook/plan.md`, published unchanged to the plan-mode file:

````markdown
# Usage meter: named categories, light and dark palettes, a theme setting

Goal: the usage meter under the prompt shows every category in a colour of its own, in a light or dark palette the person picks, with `make test` passing on `main`.

Run: you hold this plan as approved, at the session's top level. First read every file in the run book, whole: this plan and each run-book file the Roster lists, so you can answer what the coordinator sends up. Then start `runbook:work-coordinator` once, in the background, on model `sonnet` at effort `medium`, with a prompt holding the run book's absolute path, the absolute path of `plan.md` in it, this plan's Goal line, and the Glossary lines for the terms that line uses. Then answer each message it sends, by message, and change no file this plan covers. From the next line on, "you" is that coordinator.

Shape: 5 units in 3 waves. You coordinate and implement nothing; 4 workers and 1 researcher work in lanes, one worktree each.

## Glossary

- root: `/work/term-app`, the primary checkout; relative paths resolve against it, or against `<worktree>` inside a lane
- trunk: `main`, at `9e2f1c0` when this plan was written
- run book: `/work/term-app-notes/usage-meter.runbook/`. It holds this plan as `plan.md`, which is the one place the plan changes, working files under `artifacts/`, logs under `logs/`, and one file per worker; you hand each over by path and open none. It sits outside every commit.
- run log: `logs/coordinator-log.md` in the run book, yours to create and append to
- advisor: the session's main agent, which started you. It has read every run-book file, and it alone reaches a person.
- meter: the one-line bar under the prompt showing what fills the session's memory, drawn by `src/meter/render.tsx`
- category: one kind of content the meter counts, such as file reads or replies
- hotspot: `src/meter/render.tsx`, which every feature here would otherwise edit

## Target outcomes

- As an engineer glancing under the prompt mid-task, I want each category in a colour of its own, so that I can tell what fills the session without reading the legend.
  - Done when: `make test-meter` passes its "no two categories share a colour" case for both palettes.
- As an engineer working in a light terminal, I want to pick the light palette once, so that the meter stays readable without my changing terminal themes.
  - Done when: with `meter.theme = "light"` in the app config, `make meter-snapshot` prints the light palette's colours.
- As the engineer who started this run and stepped away, I want each lane to end in one message, landed or blocked on a named question, so that I return to a finished trunk or a single decision.
  - Done when: your final report lists four landed commits, or one blocked lane with its question.

## Perspective

You are the coordinator. You create worktrees, start agents, relay messages, and run the finish. Every change to a source file belongs to a worker, every worker's instructions sit in its run-book file, and every judgment call goes to the advisor by message.

## Module map

```text
modules: [name] is a unit this plan changes, (name) is code it leaves alone
  [contracts]   src/meter/contracts.ts     wave 1
  [categories]  src/meter/categories.ts    wave 2
  [theme]       src/meter/settings.ts      wave 2
  [palette]     src/meter/palette.ts       wave 2
  [render]      src/meter/render.tsx       wave 3
  (config)      src/config.ts              unchanged

relations: provider --> consumer : contract, and the data that crosses
  [contracts]  --> [categories] : the declarations of CategoryId and categorize
  [contracts]  --> [theme]      : the declarations of Theme and readTheme
  [contracts]  --> [palette]    : the declarations of Palette and paletteFor
  [contracts]  --> [render]     : every declaration below
  [categories] --> [palette]    : CategoryId, the six ids
  [categories] --> [render]     : categorize, MeterRow in, CategoryId out
  [theme]      --> [render]     : readTheme, AppConfig in, Theme out
  [palette]    --> [render]     : paletteFor, Theme in, Palette out
  (config)     --> [theme]      : AppConfig, read only
```

## Contracts

All fixed. Declared in `src/meter/contracts.ts`, owned by the unit `contracts`.

### CategoryId and categorize

- owner: `src/meter/categories.ts`, unit `categories`
- consumers: `palette`, `render`
- status: fixed

```ts
export type CategoryId = "system" | "tools" | "reads" | "writes" | "replies" | "other"
export function categorize(row: MeterRow): CategoryId // total: every row maps to one id, unknown rows to "other"
```

### Theme and readTheme

- owner: `src/meter/settings.ts`, unit `theme`
- consumers: `render`
- status: fixed

```ts
export type Theme = "light" | "dark"
export function readTheme(config: AppConfig): Theme // "dark" when meter.theme is absent or unrecognised; never throws
```

### Palette and paletteFor

- owner: `src/meter/palette.ts`, unit `palette`
- consumers: `render`
- status: fixed

```ts
export type Palette = Readonly<Record<CategoryId, string>> // "#rrggbb", no two ids sharing a value
export function paletteFor(theme: Theme): Palette
```

## Coordination

### Roster

Run-book files sit in `/work/term-app-notes/usage-meter.runbook/`.

| agent | role | type, model, effort | owns | starts in | reports to | run-book file |
| --- | --- | --- | --- | --- | --- | --- |
| you | coordinator | `runbook:work-coordinator`, sonnet, medium | this plan | wave 1 | the advisor | none |
| contracts-worker | worker | harness default, sonnet, medium | lane `meter-contracts` | wave 1 | you | `lane-meter-contracts.md` |
| palette-worker | worker | harness default, sonnet, medium | lane `meter-palette` | wave 2 | you | `lane-meter-palette.md` |
| theme-worker | worker | harness default, sonnet, medium | lane `meter-theme` | wave 2 | you | `lane-meter-theme.md` |
| categories-worker | worker | harness default, sonnet, medium | lane `meter-categories` | wave 2 | you | `lane-meter-categories.md` |
| label-researcher | researcher | harness default, haiku, high | the assertion list | wave 2 | you | `agent-label-researcher.md` |
| render-worker | integrator | harness default, opus, low | lane `meter-render` | wave 3 | you | `lane-meter-render.md` |

### Shared conventions

- Commit messages: `feat(meter): <what changed>`, lowercase, no trailing period.
- Colours are lowercase `#rrggbb` strings.
- Import contract types from `src/meter/contracts.ts`, never from another lane's module.

### Prompts

Each agent's prompt holds a greeting naming its role, the work sentence of its Roster row, the Glossary lines for the terms it uses, the Roster in a `<roster>` tag, Shared conventions in a `<conventions>` tag, its `<worktree>` path, and the line "Read [its run-book file's absolute path] first; it holds your work." Hand each run-book file over by path, unread. Pass each agent's model and effort on the spawn call.

### Waves

Wave 1: `contracts`

1. before: `make test` passes on `main`.
2. create: the worktree of lane `meter-contracts`, by its lane entry.
3. start: contracts-worker, in the background.
4. while it runs: wait for its report.
5. ends when: contracts-worker reports landed.

Wave 2: `palette`, `theme`, `categories`, and the researcher

1. before: wave 1 ended.
2. create: the worktree of each of the three lanes, by its lane entry, from `main` as it now stands.
3. start: the three workers and label-researcher, all in one message, each in the background.
4. while they run: wait for reports, and act only by the Messages table.
5. ends when: all three workers report landed, and the researcher reports its file written.

Wave 3: `render`

1. before: wave 2 ended.
2. create: the worktree of lane `meter-render`, by its lane entry, from `main` as it now stands.
3. start: render-worker, adding to its prompt the path the researcher reported.
4. while it runs: wait for its report.
5. ends when: render-worker reports landed. Then run the Finish block.

### Messages

| event | from | to | holds |
| --- | --- | --- | --- |
| a lane lands | its worker | you | `landed <SHA> <subject>`, and each contract it implemented as stated |
| a worker finds a contract wrong | that worker | you | the contract's name, the conflict, the change it proposes; that part of its work stops |
| a contract is amended | you | every worker providing or consuming it | the amended statement, quoted from this plan |
| a worker is blocked | that worker | you | one question, with the options it would choose among |
| the researcher finishes | label-researcher | you | the path of its file and the number of assertions listed |
| a worker's question is a judgment call | you | the advisor | the question as the worker put it, the lane it came from, and which lanes wait on it |
| the advisor answers | the advisor | you | the answer; you relay it to the worker word for word |

### Escalation

- A question this plan's text answers, or one a command or a read settles: answer it from the quoted line, or run or read it and answer.
- Everything else goes to the advisor, by message, as the Messages table states: a choice among approaches, a change to any contract, a change to which lane owns a file, a change to the order of waves, and a question about what an outcome means. Mark as a person's to settle each one that drops or changes a target outcome, and any deletion or push.
- While a question is out, stop only the lanes it concerns.

## Work

### Lane meter-palette (wave 2)

- worker: palette-worker
- units: `palette`
- owns: `src/meter/palette.ts`, `tests/meter/palette.test.ts`; nothing outside them
- provides: Palette and paletteFor
- consumes: CategoryId
- waits on: lane `meter-contracts`, for the declarations in `src/meter/contracts.ts`
- early start: none
- base: `main`; create the worktree from `/work/term-app` on a new branch `meter-palette` as the `worktrees` skill directs, and put the absolute path it reports into the worker's prompt as `<worktree>`
- run-book file: `/work/term-app-notes/usage-meter.runbook/lane-meter-palette.md`; hand it to the worker by path, unread

[lane entries `meter-contracts`, `meter-theme`, `meter-categories`, and `meter-render` follow, each in the same form; elided in this example]

### Finish

- after: every lane lands
- on the primary checkout: delete `src/meter/legacy-colours.ts`, which nothing imports once `meter-render` lands; its own commit
- suites: `make test`, once on `main`: every suite passes
- outcomes: `make meter-snapshot` with `meter.theme = "light"` prints the light palette's colours
- report: each lane's landed SHA and subject, from `git -C /work/term-app log --oneline main`

## Constraints

- No lane changes a fixed contract. A worker that finds one wrong stops that part of its work and reports it. A contract changes only in this plan's Contracts section, on the advisor's answer.
- Every commit goes through the pre-commit hook. A rejection is the next task.
- Nothing is pushed.
- You and every worker load the `worktrees` skill through the Skill tool before the first change, and create, provision, commit in, land, and remove each lane's worktree as it directs.
````

The run-book file at `/work/term-app-notes/usage-meter.runbook/lane-meter-palette.md`:

````markdown
# meter-palette: the light and dark colour tables

- reader: palette-worker
- not needed by: the coordinator and every other agent; each works from the plan alone
- plan: `/work/term-app-notes/usage-meter.runbook/plan.md`; read its Glossary, Constraints, Shared conventions, and the contracts CategoryId and Palette before the rest of this file
- run book: `/work/term-app-notes/usage-meter.runbook/`; put your working files under its `artifacts/` and your logs under its `logs/`
- filled by your prompt: `<worktree>`

- provisioning: `make install`, run in `<worktree>` before its first commit
- owns: `src/meter/palette.ts`, `tests/meter/palette.test.ts`; nothing outside them
- checks: `make test-meter FILE=tests/meter/palette.test.ts` passes; leave unrun `make test`, other lanes' tests, and the formatter and `tsc`, which the pre-commit hook runs
- skills: `worktrees`, loaded through the Skill tool before the first change
- delegates: none
- early start: none
- commit and land: as the `worktrees` skill directs for an assigned worktree, with `<worktree>` as that worktree, `meter-palette` as its branch, `main` as the branch it lands on, and `/work/term-app` as the primary checkout; land once the checks pass. You alone answer for `<worktree>`. A command you cannot run goes to the coordinator, whole, in a message.
- report: one final message to the coordinator, opening `landed <SHA> <subject>` or `blocked: <question>`. A contract found wrong is reported, never changed.

## Work

### palette

- makes true:
  - `paletteFor("light")` and `paletteFor("dark")` each return a colour for every `CategoryId`; `make test-meter` shows it
  - within one palette no two categories share a colour; `make test-meter` shows it
- owes: tests for each behavior in `tests/meter/palette.test.ts`, written and seen failing against the stub before the code that passes them
- known in advance: the stub the contracts lane lands throws `not implemented`, so every new test fails for that reason first
- yours to settle: the test cases, the colours themselves, and everything inside the owned paths that no contract states

## Notes
````
