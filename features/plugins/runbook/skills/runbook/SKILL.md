---
name: runbook
description: This skill should be used when the user asks to plan work, in plan mode or outside it, such as 'plan this', 'make a plan', 'how should we approach this', or 'what are the steps'; on every request to write a plan file; on every request to prepare work for another agent or a later session to carry out, such as a brief, a handoff plan, or a spec to build from; on every entry into plan mode; and whenever another agent asks for a plan of one part of a larger plan. It preps a scalable execution plan for a task. It applies whenever work is about to be planned, scoped, broken into steps, briefed, or handed to another agent or session, even when the request never says 'plan'.
---

# Runbook

For every plan you write and every exit from plan mode, optimize for a plan that solves the problem its user confirmed, that lives in its run book from its first line and reaches approval as an exact copy, and that an executor carries out holding only the plan and the files it names, with as much of the work as possible able to start at once.

## Terms

- executor: the agent that runs the plan, a fresh instance holding the plan and the files it names, and none of the conversation
- run book: the directory that holds one plan and everything stored about it. The script writes every file in it
- `[rb]`: the run book's absolute path
- plan: what the run book stores: the plan's fields, the records, and the workers. The script renders it as `plan.md` in the run book
- plan-mode file: the file the harness names in its plan mode message once plan mode is on. ExitPlanMode shows that file to the user and takes no plan text of its own
- record: one stored item about the plan, of a kind such as intent, story, unit, or contract, with an id of its own
- planning document: free text that planning produces and keeps in the run book about the plan as a whole, such as a sketch of the design
- topic: one subject the work changes, named in the few words a person would use to ask for it or to review it alone, such as "the bucket's refill rule" or "the install section of the README". Two changes share a topic only where one such name covers both without the word "and", and both serve the same story
- work unit, or unit: one topic's change that makes one commit, which passes its checks with no other unit's work present. Two topics are two units, even where one commit could hold both
- boundary: a place where the change meets code it leaves alone, or where two units meet
- contract: what both sides of a boundary rely on, such as a signature, a type, or a file format; fixed where the plan states it in full, open where only the work can show it
- foundation: work that, done ahead, sets up what later work needs or takes effort out of it: another unit waits on it, or two or more units would each settle it alone
- isolation guarantee: each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks. The plan states the guarantee, and the installing setup provides the mechanism that keeps it
- plan-changing fork: a choice whose result could change the plan's next steps
- pass: one of the eight stages of planning, listed under The passes
- delegate: an agent you start while planning, which reports to you
- worker: an agent that works a unit of the approved plan or answers a question for the run
- spawning tool: a tool in your own tool list that starts another agent, a deferred tool counted
- whoever started you: the user, where you are the session's main agent; otherwise the agent whose prompt you run under
- asking tool: AskUserQuestion, the tool that puts questions to the user as a dialog and returns their answers
- show: print in your own message text, outside every tool call

## The `runbook` command and the references

One script does every read and write of the run book. Its prefix is this command line.

```bash
uv run --python 3.15 --no-project "${CLAUDE_SKILL_DIR}/scripts/runbook.py"
```

`runbook` below stands for that prefix; write it out in full in every call. Where `${CLAUDE_SKILL_DIR}` shows unexpanded, put the base directory the skill was loaded from in its place. Where `uv` is missing, install it first with `curl -LsSf https://astral.sh/uv/install.sh | sh`.

The `open` call copies two values from the lines below, each as it stands here.

- the home template: `${user_config.runbook_home}`
- the plugin data directory: `${CLAUDE_PLUGIN_DATA}`

`[refs]` is `${CLAUDE_SKILL_DIR}/references`. Every file named below and in those files is a path inside it; open each with your file-reading tool when a step names it, and read it whole before the next act.

Read `[refs]/calls.md` now, and follow it for every call.

## Standing through every pass

- Every plan has a run book, a plan with one unit included.
- Until approval, change nothing outside the run book, and change the run book through `runbook` commands alone. The plan-mode file receives the plan by `publish` alone. Work the user asks for mid-planning goes by `sort-request.md`.
- Write each pass's results as records when they arrive, and gather only what an open record or the align pass's readings step asks for.
- Free text a later reader needs whole, made in any pass, goes into the run book with `document put`, or with `context put` where it bears on one unit alone.
- Whenever what the pass waits on changes, store it with `wait set`, and with `wait clear` once nothing is waited on.
- Planning that stopped starts again from the run book: run `status`, read the reference of the pass it names, and start at that pass's first step, on what `wait` names.
- Where a message arrives mid-pass that asks for anything other than an answer to what the pass put to its sender, read `sort-request.md` before the pass's next step.
- Where plan mode is on and the harness refuses a call that writes: with a user in the session, ask the user to lift plan mode, carry on with every step that writes nothing, and hold each write until it is lifted; otherwise send the refusal to whoever started you.
- Entering plan mode and asking a person belong to the session's main agent alone. Where another agent started you, your questions go to whoever started you, and your plan goes back by the first arm of the exit pass.
- A pass ends when the `pass move` its Next guard chose answers `"ok": true`.

## The passes

Planning runs as a loop of eight passes, entered in this order and left by each pass's own Next guard. Read a pass's file when planning enters the pass.

| pass | settles | file |
| --- | --- | --- |
| align | what the work is, confirmed by the user | `align.md` |
| size | how many repositories and sessions the work spans | `size.md` |
| gather | the facts, the tools, the units, and the contracts | `gather.md` |
| settle | where each unknown and each plan-changing fork gets closed | `settle.md` |
| ask | each choice only the user makes | `ask.md` |
| write | the plan's fields, complete for an executor | `write.md` |
| verify | that the plan reads right to its executor, on current sources | `verify.md` |
| exit | the plan's approval, or its return to whoever started you | `exit.md` |

## Moments

Read each file below at the moment it serves, in whichever pass that moment arrives.

| file | the moment it serves |
| --- | --- |
| `story-form.md` | writing or testing a story record |
| `asking.md` | putting a question to the user or to whoever started you |
| `sort-request.md` | a message that asks for something other than an answer to what the pass put to its sender |
| `delegate-question.md` | a read, a check, a measurement, or research a pass needs |

## Start

Read `[refs]/align.md`.
