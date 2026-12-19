# Example: a coordinated plan

Three features that would each have edited one render file in turn. The request names three topics, so the align pass wrote a story line for each, and one more for the person waiting on the run. The gather pass cut a unit per topic, and `runbook waves` named `src/meter/render.tsx` as a path all three would own. Fixing three contracts took every feature's logic out of that file and left it to one integrator, with a foundation unit ahead that declares the contracts in code. That made five unit records, so `runbook status` reported `worked_by` as `coordinator` and `form` as `brief`.

`runbook waves` printed three waves with a widest of 3, and the repository's `CONTRIBUTING.md` names how the setup keeps two workers' changes apart, `make lane` and `make land`. The isolation size line therefore names that mechanism, every worker gets a lane, and every worker's file is a `lane-` file. `runbook plan new` wrote the brief template into `plan.md` with the Run line for a coordinator filled, and `runbook file new` wrote each worker file's header and body.

The plan holds what the coordinator acts on and what every agent shares, and it holds every part its records require: with no document under Read first, it leaves out Read first and Amendments, and with no subplan it leaves out Subplans. Each worker's material sits in the run book beside `plan.md`, one file per reader. The run-book home was set to `{home}/plans/{project}/{plan}.runbook`, so `runbook init --plan-name usage-meter`, run inside the repository at `~/code/term-app`, created the run book at `~/plans/term-app/usage-meter.runbook`. The plugin was installed at `~/plugins/runbook`, and the session's agent list held `runbook:work-coordinator` and `general-purpose`. `runbook plan new` writes each of those paths in full; this example writes the home directory as `~`.

The plan below is whole. Of the six worker files, this example prints one lane file and the researcher's file; a real run book holds all six, each filled the same way.

**Example 2:**

Input: "Plan the usage meter work: a colour per category, light and dark palettes, and a setting to pick one. Get as much of it as possible running at once."

Output, the plan at `~/plans/term-app/usage-meter.runbook/plan.md`, which `runbook lint` passes and `runbook publish` copies unchanged to the plan-mode file:

````markdown
# Usage meter: a colour per category, light and dark palettes, a theme setting

Goal: the usage meter under the prompt shows every category in a colour of its own, in a light or a dark palette that a setting in the app config picks, with `make test` passing on `main`.

Run: you hold this plan as approved, at the session's top level. Run `uv run --python 3.15 --no-project ~/plugins/runbook/skills/runbook/scripts/runbook.py handover --runbook ~/plans/term-app/usage-meter.runbook` and read what it prints: a summary of the plan's records, each design note in full, and the path of every other file in the run book. Open a worker's file or a subplan only when a question names it. Then, before any edit, start `runbook:work-coordinator` once, in the background, on model `sonnet` at effort `medium`, with a prompt holding the run book's absolute path, the absolute path of `plan.md` in it, this plan's Goal line, the Glossary lines for the terms that line uses, and the Glossary's `runbook` line. Then answer each message it sends, by message, and change no file this plan covers. From the next line on, "you" is that coordinator.

Shape: 5 units in 3 waves, worked by a coordinator: you coordinating 5 workers and 1 researcher, each worker in a lane of its own made by `make lane`, in one repository and one session.

## Glossary

- run book: `~/plans/term-app/usage-meter.runbook`. It holds this plan as `plan.md`, which is the one place the plan changes, design notes under `artifacts/`, the run log under `logs/`, and one file per worker. Read it with `runbook read` and change it with `runbook put` and `runbook edit`. It sits outside every commit.
- `runbook`: the command prefix `uv run --python 3.15 --no-project ~/plugins/runbook/skills/runbook/scripts/runbook.py`. Every `runbook` command in this plan and in the run book's files is this prefix, then the command.
- run log: `logs/coordinator-log.md` in the run book, a view the CLI writes from the events you record with `runbook log` and `runbook land`
- advisor: the session's main agent, which started the coordinator of the plan a person approved. It has read what `runbook handover` printed, opens a worker's file only when a question names it, and alone reaches a person.
- root: `~/code/term-app`; every relative path in this plan resolves against it, or against `<workspace>` inside a lane
- trunk: `main`, the branch every worker's change lands on, at `9e2f1c0` when this plan was written
- lane: one worker's own copy of the repository's files, a branch named for the lane with a checkout of its own under `~/code/term-app-lanes/`, made by `make lane` and landed and removed by `make land`
- `<workspace>`: the absolute path of a lane's checkout, which `make lane` prints and you put into that worker's prompt
- meter: the one-line bar under the prompt showing what fills the session's memory, drawn by `src/meter/render.tsx`
- category: one kind of content the meter counts, such as file reads or replies
- hotspot: `src/meter/render.tsx`, which every feature here would otherwise edit

## Target outcomes

- As an engineer glancing under the prompt mid-task, when the meter shows several categories at once, I want each category in a colour of its own, so that I can tell what fills the session without reading the legend.
  - Done when: `make test-meter` passes its "no two categories share a colour" case for both palettes.
- As an engineer working in a light terminal, when the meter's dark colours wash out against my background, I want a light palette beside the dark one, so that the meter stays readable in either terminal.
  - Done when: `make meter-snapshot THEME=light` and `make meter-snapshot THEME=dark` each print six colours, and no colour appears in both.
- As an engineer who has chosen a palette, when I start the app, I want it to read my choice from the app config, so that I set it once and never pass a flag.
  - Done when: with `meter.theme = "light"` in the app config, `make meter-snapshot` prints the light palette's colours, and with the setting absent it prints the dark palette's.
- As the engineer who started this run and stepped away, when I come back, I want each worker's result as one landing record or one named question, so that I return to a finished trunk or a single decision.
  - Done when: your final report holds five landing records, each with the command that shows its change, or names each blocked worker with its question.

No early stop is allowed. The work starts from `main` at `9e2f1c0`, where `make test` passed on 2031-04-02 and `src/meter/render.tsx` holds the colours, the row grouping, and the drawing in one file.

## Perspective

You are the coordinator. You implement nothing, open no worker's file, and send every judgment call to whoever started you by message. You make each wave's lanes, start its agents, relay messages, record each landing, and run the finish.

## Task

Run the three waves below, then the Finish block. The work closes when all five lanes have landed on `main`, each with a landing record, and each line of the Finish block has run with its result recorded. The engineers who meet the result read this meter many times an hour; a colour that two categories share, or a palette unreadable in their terminal, costs them the glance the meter exists for.

## Decisions

| decision | source |
| --- | --- |
| The six categories are system, tools, reads, writes, replies, and other | shown: `src/meter/render.tsx` groups rows under these six today |
| The dark palette is the default, used when `meter.theme` is absent or unrecognised | said: the answer to the ask pass's question on the default |
| Each feature's logic moves into a module of its own, and `src/meter/render.tsx` goes to one integrator | inferred: `runbook waves` named that file as a path three units would own |
| Workers run in lanes made by `make lane` | inferred: `CONTRIBUTING.md`, "Working in parallel", names it as how this repository keeps two changes apart |

## Module map

```text
modules: a name in square brackets is a unit this plan changes, a name in round brackets is code it leaves alone
  [contracts]   src/meter/contracts.ts, tests/meter/contracts.test.ts    wave 1
  [categories]  src/meter/categories.ts, tests/meter/categories.test.ts  wave 2
  [theme]       src/meter/settings.ts, tests/meter/settings.test.ts      wave 2
  [palette]     src/meter/palette.ts, tests/meter/palette.test.ts        wave 2
  [render]      src/meter/render.tsx, tests/meter/render.test.tsx        wave 3
  (config)      src/config.ts                                            unchanged

relations: provider --> consumer : contract, and the data that crosses
  [contracts]  --> [categories] : categorize; its declaration and the CategoryId type
  [contracts]  --> [theme]      : readTheme; its declaration and the Theme type
  [contracts]  --> [palette]    : paletteFor; its declaration with the Palette, CategoryId, and Theme types
  [categories] --> [render]     : categorize; MeterRow in, CategoryId out
  [theme]      --> [render]     : readTheme; AppConfig in, Theme out
  [palette]    --> [render]     : paletteFor; Theme in, Palette out
  (config)     --> [theme]      : AppConfig; read only
```

## Contracts

Every contract below is fixed. The unit `contracts` puts each declaration into `src/meter/contracts.ts` as written here, and the unit named as implementing it exports a value of that type under the contract's name.

### categorize

- owner: `src/meter/contracts.ts`, unit `contracts`
- consumers: `categories`, which implements it; `render`
- status: fixed

```ts
export type CategoryId = "system" | "tools" | "reads" | "writes" | "replies" | "other"
export type Categorize = (row: MeterRow) => CategoryId // total: every row maps to one id, an unknown row to "other"
```

### readTheme

- owner: `src/meter/contracts.ts`, unit `contracts`
- consumers: `theme`, which implements it; `render`
- status: fixed

```ts
export type Theme = "light" | "dark"
export type ReadTheme = (config: AppConfig) => Theme // "dark" when meter.theme is absent or unrecognised; never throws
```

### paletteFor

- owner: `src/meter/contracts.ts`, unit `contracts`
- consumers: `palette`, which implements it; `render`
- status: fixed

```ts
export type Palette = Readonly<Record<CategoryId, string>> // lowercase "#rrggbb", no two ids sharing a value
export type PaletteFor = (theme: Theme) => Palette
```

### AppConfig

- owner: `src/config.ts`, which this plan leaves alone
- consumers: `theme`
- status: fixed; it stays as it is. Only `theme` meets it, so its full statement sits in that unit's file.

## Coordination

### Roster

| agent | role | work | type, model, effort | owns | starts in | reports to | run-book file |
| --- | --- | --- | --- | --- | --- | --- | --- |
| you | coordinator | runs this plan | `runbook:work-coordinator`, sonnet, medium | this plan | wave 1 | the advisor | none |
| contracts | worker | Declares the three meter contracts as types in one module that every other unit imports. | `general-purpose`, sonnet, medium | lane `contracts` | wave 1 | you | `~/plans/term-app/usage-meter.runbook/lane-contracts.md` |
| categories | worker | Builds the function that maps each meter row to one of six category ids. | `general-purpose`, sonnet, medium | lane `categories` | wave 2 | you | `~/plans/term-app/usage-meter.runbook/lane-categories.md` |
| theme | worker | Builds the function that reads the light or dark choice from the app config. | `general-purpose`, sonnet, medium | lane `theme` | wave 2 | you | `~/plans/term-app/usage-meter.runbook/lane-theme.md` |
| palette | worker | Builds the light and dark colour tables, one colour per category in each. | `general-purpose`, sonnet, medium | lane `palette` | wave 2 | you | `~/plans/term-app/usage-meter.runbook/lane-palette.md` |
| label-researcher | researcher | Lists each assertion in the render tests that names a colour or a category label. | `general-purpose`, haiku, high | the assertion list | wave 2 | you | `~/plans/term-app/usage-meter.runbook/agent-label-researcher.md` |
| render | integrator | Rewrites the render file to draw each row through the three modules, with its own colours and grouping removed. | `general-purpose`, opus, low | lane `render` | wave 3 | you | `~/plans/term-app/usage-meter.runbook/lane-render.md` |

### Shared conventions

- Commit messages: `feat(meter): <what changed>`, lowercase, no trailing period.
- Colours are lowercase `#rrggbb` strings.
- Import contract types from `src/meter/contracts.ts`, never from another lane's module.

### Prompts

Each agent's prompt holds a greeting naming its role, the work sentence of its Roster row, the Glossary lines for the terms it uses with the `runbook` line among them, its own Roster row and every other agent's name and owned paths in a `<roster>` tag, Shared conventions in a `<conventions>` tag, the values that fill its placeholders, and the line "Read <its run-book file's absolute path> first; it holds your work." Hand each run-book file over by path, unread. Pass each agent's model and effort on the spawn call. A worker opens no other worker's file, and sends a question about another worker's material to you.

### Waves

Wave 1: `contracts`

1. before: `make test`, run at the root on `main`, passes.
2. create: `make lane NAME=contracts`, run at the root.
3. start: contracts, in the background.
4. while they run: wait for reports, and act only by the Messages table.
5. ends when: contracts reported landed, and its landing stands recorded.

Wave 2: `categories`, `theme`, `palette`, and the researcher

1. before: `git -C ~/code/term-app log --oneline -1 main -- src/meter/contracts.ts` prints the commit wave 1 landed.
2. create: `make lane NAME=categories`, `make lane NAME=theme`, and `make lane NAME=palette`, each run at the root, one after another.
3. start: categories, theme, palette, and label-researcher, all in one message, each in the background.
4. while they run: wait for reports, and act only by the Messages table.
5. ends when: all three workers reported landed, each landing stands recorded, and label-researcher reported its file written.

Wave 3: `render`

1. before: `git -C ~/code/term-app log --oneline main -- src/meter/categories.ts src/meter/settings.ts src/meter/palette.ts` prints the three commits wave 2 landed.
2. create: `make lane NAME=render`, run at the root.
3. start: render, in the background, adding to its prompt the path label-researcher reported.
4. while they run: wait for reports, and act only by the Messages table.
5. ends when: render reported landed, and its landing stands recorded. Then run the Finish block.

### Messages

| event | from | to | holds |
| --- | --- | --- | --- |
| a lane lands | its worker | you | the commit's SHA and subject, the base SHA its change starts from, its branch and rebase outcome, and each contract it implemented exactly as stated; you record it with `runbook land` |
| a lane a worker waits on lands | you | the waiting worker | the SHA, and the order to start |
| a worker finds a contract wrong | that worker | you | the contract's name, the conflict, the change it proposes; that part of its work stops |
| a contract is amended | you | every worker providing or consuming it | the amended statement, quoted from this plan |
| a worker is blocked | that worker | you | one question, with the options it would choose among |
| the researcher finishes | label-researcher | you | the answer, the file it wrote it to, and the unit that consumes it, `render` |
| a worker's question is a judgment call | you | the advisor | the question as the worker put it, the worker it came from with its file's path where the question rests on that file, and which workers wait on it |
| the answer arrives | the advisor | you | the answer; you relay it to the worker word for word |

Every final report opens `landed <SHA> <subject>` or `blocked: <question>`, then `base <SHA>`, then what changed, then what the next wave must know.

### Escalation

- A question this plan's text answers, or one a command or a read settles: answer it from the quoted line, or run or read it and answer.
- Everything else goes to whoever started you, by message, as the Messages table states: a choice among approaches, a change to any contract, a change to who owns a path, a change to the order of waves, a question about what an outcome means, and a change to the six category ids. Mark as a person's to settle each one that drops or changes a target outcome, and any deletion, push, or publication this plan's text does not hold word for word.
- While a question is out, stop only the workers it concerns.

## Work

Wave 1 holds `contracts`. Wave 2 holds `categories`, `theme`, and `palette`. Wave 3 holds `render`.

### Lane contracts (wave 1)

- worker: contracts
- units: `contracts`
- makes true:
  - contracts: every other unit imports the types `CategoryId`, `Categorize`, `Theme`, `ReadTheme`, `Palette`, and `PaletteFor` from `src/meter/contracts.ts`, each as the Contracts section states it.
- owns: `src/meter/contracts.ts`, `tests/meter/contracts.test.ts`; nothing outside them
- provides: categorize, readTheme, and paletteFor, each as its declaration
- consumes: none
- waits on: none
- early start: none
- base: `main` as it stands when wave 1 begins
- workspace: `make lane NAME=contracts`, run at the root, which makes the branch `contracts` from `main` with a checkout at `~/code/term-app-lanes/contracts` and prints that path; put the absolute path it gives into the worker's prompt as `<workspace>`
- run-book file: `~/plans/term-app/usage-meter.runbook/lane-contracts.md`; hand it to the worker by path, unread

### Lane categories (wave 2)

- worker: categories
- units: `categories`
- makes true:
  - categories: `categorize` returns one of the six category ids for every meter row, and "other" for a row of an unknown kind.
- owns: `src/meter/categories.ts`, `tests/meter/categories.test.ts`; nothing outside them
- provides: categorize, as its implementation
- consumes: none
- waits on: lane `contracts`, for the `Categorize` and `CategoryId` declarations in `src/meter/contracts.ts`
- early start: none
- base: `main` as it stands when wave 2 begins
- workspace: `make lane NAME=categories`, run at the root, which makes the branch `categories` from `main` with a checkout at `~/code/term-app-lanes/categories` and prints that path; put the absolute path it gives into the worker's prompt as `<workspace>`
- run-book file: `~/plans/term-app/usage-meter.runbook/lane-categories.md`; hand it to the worker by path, unread

### Lane theme (wave 2)

- worker: theme
- units: `theme`
- makes true:
  - theme: `readTheme` returns "light" or "dark" from `meter.theme` in the app config, and "dark" when the setting is absent or unrecognised.
- owns: `src/meter/settings.ts`, `tests/meter/settings.test.ts`; nothing outside them
- provides: readTheme, as its implementation
- consumes: AppConfig
- waits on: lane `contracts`, for the `ReadTheme` and `Theme` declarations in `src/meter/contracts.ts`
- early start: none
- base: `main` as it stands when wave 2 begins
- workspace: `make lane NAME=theme`, run at the root, which makes the branch `theme` from `main` with a checkout at `~/code/term-app-lanes/theme` and prints that path; put the absolute path it gives into the worker's prompt as `<workspace>`
- run-book file: `~/plans/term-app/usage-meter.runbook/lane-theme.md`; hand it to the worker by path, unread

### Lane palette (wave 2)

- worker: palette
- units: `palette`
- makes true:
  - palette: `paletteFor` returns, for each theme, a colour for every category id, with no two ids sharing a colour.
- owns: `src/meter/palette.ts`, `tests/meter/palette.test.ts`; nothing outside them
- provides: paletteFor, as its implementation
- consumes: none
- waits on: lane `contracts`, for the `PaletteFor`, `Palette`, `CategoryId`, and `Theme` declarations in `src/meter/contracts.ts`
- early start: none
- base: `main` as it stands when wave 2 begins
- workspace: `make lane NAME=palette`, run at the root, which makes the branch `palette` from `main` with a checkout at `~/code/term-app-lanes/palette` and prints that path; put the absolute path it gives into the worker's prompt as `<workspace>`
- run-book file: `~/plans/term-app/usage-meter.runbook/lane-palette.md`; hand it to the worker by path, unread

### Lane render (wave 3)

- worker: render
- units: `render`
- makes true:
  - render: the meter draws each row in the colour `paletteFor(readTheme(config))` gives for `categorize(row)`, and `src/meter/render.tsx` holds no colour and no grouping rule of its own.
- owns: `src/meter/render.tsx`, `tests/meter/render.test.tsx`; nothing outside them
- provides: none
- consumes: categorize, readTheme, paletteFor
- waits on: lane `categories`, for `categorize` in `src/meter/categories.ts`; lane `theme`, for `readTheme` in `src/meter/settings.ts`; lane `palette`, for `paletteFor` in `src/meter/palette.ts`
- early start: none
- base: `main` as it stands when wave 3 begins
- workspace: `make lane NAME=render`, run at the root, which makes the branch `render` from `main` with a checkout at `~/code/term-app-lanes/render` and prints that path; put the absolute path it gives into the worker's prompt as `<workspace>`
- run-book file: `~/plans/term-app/usage-meter.runbook/lane-render.md`; hand it to the worker by path, unread

### Finish

- after: every worker lands, each with a landing record that `runbook land` wrote
- on the trunk: none
- simplify: none
- suites: `make test`, run once at the root on `main`: every suite passes
- outcomes: `make test-meter` passes its "no two categories share a colour" case for both palettes; `make meter-snapshot THEME=light` and `make meter-snapshot THEME=dark` each print six colours, with no colour in both; with `meter.theme = "light"` in the app config `make meter-snapshot` prints the light palette's colours, and with the setting absent the dark palette's; record each result with `runbook log --kind check`
- report: one line per worker, from its landing record as `runbook land` printed it: the worker, the landed SHA and subject, the base SHA, the range between them, and the diff command, which shows that worker's whole change; the branch and the rebase outcome where the record holds them. Name each worker that has no landing record.

## Tooling

- `make test`, run at the root on `main` at `9e2f1c0`: every suite passed, 2031-04-02.
- `make test-meter`, run at the root on `main` at `9e2f1c0`: passed, 2031-04-02.
- `make meter-snapshot`, run at the root on `main` at `9e2f1c0`: printed the six categories in the colours `src/meter/render.tsx` holds today, 2031-04-02.

## Constraints

- Isolation: each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks. Each lane entry's owns line keeps the first half. This repository's lanes keep the second, as `CONTRIBUTING.md`, "Working in parallel", states them: `make lane NAME=<lane>`, run at the root, makes the branch and its checkout from `main` and installs dependencies there; a worker commits inside its own checkout with `git -C <workspace> commit`; `make land NAME=<lane>`, run at the root, rebases the branch onto `main`, moves `main` forward to it, and removes the checkout. You and each lane's worker follow these for every act that creates, commits in, lands, or removes a lane's checkout.
- No worker changes a fixed contract. A worker that finds one wrong stops that part of its work and reports it. A contract changes only in this plan's Contracts section, on the advisor's answer.
- Every commit goes through the pre-commit hook, which runs the formatter and `tsc`. A rejection is the worker's next task.
- A request arriving mid-work joins the lane whose functions or regions it rewrites, or waits until that lane lands, and otherwise becomes a new lane through an entry and a file of its own.
- `main` is pushed only with a person's approval, after the Finish block's suites pass.

## Invitations

- Where the spawning tool refuses wave 2's four agents in one message, start as many as it allows and the rest as each one ends; record the order with `runbook log`.
- A worker whose delegate the spawning tool refuses does that part itself.
- A failed step, or evidence that contradicts a line of this plan, stops the lanes it concerns; report what broke, what it cost, and what it changes next.

## Verification

- A colour per category: `make test-meter` passes its "no two categories share a colour" case for both palettes. It could pass while the meter still draws its old colours, since the case reads the palette alone; the snapshot checks below close that.
- Light and dark palettes: `make meter-snapshot THEME=light` and `make meter-snapshot THEME=dark` each print six colours, and no colour appears in both. It could pass with a light palette unreadable on a light background; the check left to a person closes that.
- The setting: with `meter.theme = "light"` in the app config, `make meter-snapshot` prints the light palette's colours, and with the setting absent it prints the dark palette's. It could pass with an unrecognised value throwing; `theme`'s own tests cover that value.
- The run's report: your final report holds five landing records, each with its diff command, or names each blocked worker with its question. `runbook run finish` exits 1 while a story's check has no recorded result.
- The one suite run: `make test`, once at the root on `main`, after the last landing: every suite passes.
- Left to a person: open the app in a light terminal with `meter.theme = "light"` and read the meter; all six categories are legible.
````

The lane file at `~/plans/term-app/usage-meter.runbook/lane-palette.md`:

````markdown
# palette: the light and dark colour tables

- reader: palette
- not needed by: the coordinator and every other agent; each works from the plan alone
- plan: `~/plans/term-app/usage-meter.runbook/plan.md`; before the rest of this file, read its Glossary, Constraints, Shared conventions, and the contracts categorize, readTheme, and paletteFor, each through `runbook read --runbook ~/plans/term-app/usage-meter.runbook --file plan.md --section` followed by the heading's text
- run book: `~/plans/term-app/usage-meter.runbook`. Of the workers' files in it, open this one alone, and leave every other worker's file and every subplan unopened.
- output: send each command's output and each log to a file in your own working directory, left uncommitted, or under `/tmp`; the run book takes none of it
- notes: add under `## Notes`, through `runbook edit --runbook ~/plans/term-app/usage-meter.runbook --file lane-palette.md`, each decision you make that a later agent on the same work would need, so a replacement resumes from this file
- filled by your prompt: `<workspace>`

- provisioning: none; `make lane` installs dependencies when it makes the checkout
- owns: `src/meter/palette.ts`, `tests/meter/palette.test.ts`; nothing outside them
- isolation: you work in `<workspace>` and nowhere else. Each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks. Your lane is the branch `palette` with a checkout of its own at `<workspace>`, so run every command there, and read and change no file under the root or under another lane's checkout.
- checks: `make test-meter FILE=tests/meter/palette.test.ts` passes, each run in the foreground from `<workspace>`; leave unrun the full suite, other lanes' tests, and what the commit hook runs: the formatter and `tsc`
- leave undone: a push; a check, suite, or formatter run over files outside your owns line; an edit outside your owns line, a shared file such as a README or a module holding a contract included, which goes to the coordinator in a message; an end to your turn while a command you started still runs in the background; a revert or hand edit of what a formatter or linter changed, since every such change, in a file outside your owns line too, stays as the tool left it and goes into your commit
- skills: none
- delegates: none; you write each one's prompt, each works only inside `<workspace>` on this lane's files, and each reports to you
- early start: none
- commit and land: before your first change, note the commit `<workspace>` starts from as your base SHA. Once the checks pass, land your change on `main` as one commit: commit with `git -C <workspace> commit` through the pre-commit hook, squash to one commit where you made several, then run `make land NAME=palette` at the root, `~/code/term-app`, which rebases the branch onto `main`, moves `main` forward to it, and removes the checkout. Note the commit your change became on the trunk as your landed SHA. You alone answer for `<workspace>`: every change, commit, check, and landing step in it is yours. A command you cannot run goes to the coordinator, whole, in a message.
- report: once the lane has landed or a blocker stops it, one final message to the coordinator, opening `landed <SHA> <subject>` with your landed SHA, or `blocked: <question>`, then `base <SHA>` with your base SHA, then, where the setup gave you a branch, `branch <name>` and one of `rebase none`, `rebase clean`, or `rebase resolved <files>`, then what changed, then what the next wave must know. A contract found wrong is reported, never changed.

## Work

### palette

- makes true:
  - `paletteFor("light")` and `paletteFor("dark")` each return a colour for every `CategoryId`; `make test-meter FILE=tests/meter/palette.test.ts` shows it
  - within one palette no two categories share a colour, and no colour appears in both palettes; the same command shows it
- owes: tests for each behavior in `tests/meter/palette.test.ts`, written and seen failing before the code that passes them
- known in advance: `src/meter/palette.ts` does not exist on `main`, so each new test fails first on the missing import; the colours `src/meter/render.tsx` holds today are the dark palette's starting point, read 2031-04-02
- yours to settle: the test cases, the colours themselves, and everything inside the owned paths that no contract states

## Notes
````

The researcher's file at `~/plans/term-app/usage-meter.runbook/agent-label-researcher.md`:

````markdown
# label-researcher: the assertions the render rewrite must change

- reader: label-researcher
- not needed by: the coordinator and every other agent; each works from the plan alone
- plan: `~/plans/term-app/usage-meter.runbook/plan.md`; before the rest of this file, read its Glossary, Constraints, Shared conventions, and the contracts categorize and paletteFor, each through `runbook read --runbook ~/plans/term-app/usage-meter.runbook --file plan.md --section` followed by the heading's text
- run book: `~/plans/term-app/usage-meter.runbook`. Of the workers' files in it, open this one alone, and leave every other worker's file and every subplan unopened.
- output: send each command's output and each log to a file in your own working directory, left uncommitted, or under `/tmp`; the run book takes none of it
- notes: add under `## Notes`, through `runbook edit --runbook ~/plans/term-app/usage-meter.runbook --file agent-label-researcher.md`, each decision you make that a later agent on the same work would need, so a replacement resumes from this file
- filled by your prompt: none

- question: which assertions in `tests/meter/render.test.tsx` on `main` compare against a colour literal or a category label. An answer lists each one with its line number and the literal it compares against, and says so where there are none.
- writes to: `artifacts/render-assertions.md` in the run book, through `runbook put --runbook ~/plans/term-app/usage-meter.runbook --file artifacts/render-assertions.md --output`, with the answer on stdin
- consumed by: `render`, which opens each listed line before it rewrites the assertion
- report: one final message to the coordinator, holding the answer and the path it was written to

## Notes
````
+
