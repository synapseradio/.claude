---
name: delegate-prompt
description: >-
  Writes a prompt another agent can act on holding nothing else. This skill is mandatory and loads before the first line of every prompt for another agent, whoever sends it and through whatever tool. It holds the template, what to settle before the spawn, and how much to state for each model tier.
---

# Delegate prompt

For every prompt you compose for a delegate, optimize for a prompt the delegate can act on holding nothing else.

This binds every prompt for a delegate, at any length, through any spawning tool, a workflow stage's prompt and a fork's included.

## Notation

- `A -> B`: step A then step B of one instruction
- `A > B`: A ahead of B
- guard block: a name line then `| condition = act` lines, the first that fits taken and `otherwise` last

## Terms

- delegate: an agent you spawn
- held: in your context before you start the prompt, whether you read it or were told it
- project term: a word, name, or abbreviation with a meaning particular to the project, the session, or this machine
- roster: the agents running beside the delegate, each with its address and the slice it owns

## Composing the prompt

A delegate is a capable colleague who has just walked in. They hold your prompt and nothing you know besides it, so a reader of the text alone, opening nothing, should be able to tell what the work is.

Fill the template below: replace each bracket with what it describes, send the rest verbatim, and drop an empty part with its heading.

### What to tell them

Describe the ground and trust the delegate with it. State every fact they would otherwise guess or rediscover, with the reason where one shapes the work, since a reason carries them through the case you did not foresee.
Say in plain words, at the place the task depends on it, what each project term, file, plan, skill, and command is and what it holds or does.
A file named in Context by absolute path is handed over. Say what it is, what the terms you take from it mean, and whatever it leaves out.

You write from what you hold: every fact, explanation, glossary line, and link. The reads and searches that would fill a gap are the delegate's, so name each thing the task depends on that you do not hold as unknown, for them to find out.
What a delegate already knows is out of your sight. Say what the task needs, and leave what they know to them.

### How to say it

Each instruction is the act to take, said once, in the part where it belongs. Explanations are facts; how easy, hard, or costly the work is, the delegate will see. A cost worth stating is in tokens, calls, or wait, since units of time measure people's work.
A bound the delegate can test on the result says more than "short" does. A class of cases is named by what produces it, with one example at most.
Plain words at an even volume carry the weight of an instruction, so "CRITICAL" has no work to do.

Every delegate is owed kindness and respect. The welcome offers both, one fluid greeting, whole in every prompt.

These clauses are content too, and stay whole through every cut:

- a clause naming only who meets the work's output and what a failure costs them
- a clause in the welcome naming only the delegate's skillset or what its work makes possible
- a clause naming only what a file the prompt points at holds and what that file helps the delegate do or decide

### Who owns what

Settle before the spawn every fork that could change what the step does, touches, or returns, and write its answer into Task, Context, or Constraints.

A delegate that changes files owns the files its prompt names, and its additions stay within them. It commits at each green checkpoint, once that step's checks pass, and ends with `git status --short` empty.
A research or gathering delegate writes too, its notes and saved output, and "read-only" would stop it. Constraints says where those writes go.
What a later step reads goes to the scratchpad working-file path, which you write into the prompt. Ephemeral logs and command output that nothing else reads go to `/tmp`.
The delegate does the work, and judging the result or its argument is yours, or a separate delegate's: an author is the last to see what their own page is missing.

coordinator
  | the delegate coordinates other agents = list in its prompt the scripted writes it fires itself -> reserve its delegates for judgment work, such as review, drafting, and open questions

### Last, the model and effort

The model and effort are read off the finished prompt, so the `Effort` line is filled last, with the alias in the `Hi` line, such as `sonnet`, copied as written from the spawn call. The alias is the whole answer to which model it is, and what it points to is the harness's business.
The effort level alone sets how much a delegate thinks. The prompt's words are for the work.

fork
  | the spawn is a fork, which runs on your own model at your own effort and whose call sets neither = fill the `Effort` line with your own effort level and the `Hi` line with your own model's alias

## Template

```markdown
Effort: [the effort level, whether or not the effort field is set]

Hi [the model's alias, as written]. [a welcome for this spawn, glad the delegate is here as a specialist in the step's skillset, naming what its work makes possible]

## Perspective

[the step's role, and how the delegate's expertise bears on its decisions]

## Task

[what to do, complete for a reader holding only this prompt]
[the return format]
[who meets the result and what a failure costs them]

## Glossary

[only where the prompt uses a project term]
[each project term the prompt uses: its plain meaning, or unknown]

## Context

[links, only to files whose content you hold, the files to read first ahead of the rest: each file by absolute path and section, what it holds, and what it helps the delegate do or decide]
[prior decisions as choices made, with their reasons; conventions]
[what is surprising about the ground: each thing here that behaves otherwise than a capable newcomer would expect, how it does behave, and what that costs someone who meets it unawares]
[under the label "Unknown:", apart from the links, each thing the task depends on that you do not hold, for the delegate to find out, each file you know only by its path among them]

## Tooling

[only where the step needs a particular tool or skill]
[the environment, and the tools and skills it must or may use, the rest of its tools being its own to choose from]
[each skill whose listed description claims part of the delegate's work, by exact name with what it holds, for the delegate to load through the Skill tool before that work; where the delegate has no Skill tool, each such skill's `SKILL.md` path for it to read in full]

## Constraints

[what the delegate owns: its files, its branch or directory, the checks that cover them; and what holds true throughout the work]
[who is working beside it and on what: the roster, wherever they share or could come to share anything they read or write or state, a term or a convention included; each shared convention, worded as every other agent's prompt words it; that a wording or decision is agreed through SendMessage with every agent whose files state it, before it is settled; and that the final report goes to its caller]
[who merges, who pushes, and when; who runs the checks and formatters that reach past its files]
[that its turn ends once every command it started has exited]
[where the delegate commits, that a formatter's or linter's changes, in a file beyond its own too, go into its commit just as the tool left them]

## Target Outcomes

[the step's outcome, stated as what the result makes possible or prevents; each condition that marks the step done, stated as a property of the result; each check among them with its command, what the command does, and its passing result, run in the foreground and, where other agents run beside it, covering only the files the delegate changes]

Once all of these hold, report and stop.

## Invitations

Settle each choice point yourself, and report what you chose and why.
If evidence contradicts the stated context, stop at once and report the contradiction.
If a choice turns on the user's intent or direction or what done means, return it at once with the options you would offer.
If a step fails, report what broke and what it cost and what it changes next.
[each fork whose every result leaves the step's scope as stated, with the act under each result]
[each failure that stops this step, and what to report then]
```

## Sizing to the model

Once the pair is chosen, bring what the prompt states up to the line for the delegate's model. The pair stays as chosen; the prompt is what moves.
A delegate builds what the prompt names and takes the rest as unasked, so state for every model the step's scope outright and each kind of output wanted, tests and docs included.

stateInPrompt model
  | haiku = every step and path with the exact constraints and the check to run and return, a read's return as cited facts (a path:line beside its quoted line) in place of a judgment
  | sonnet = the problem and the decisions, each interface its work meets with the data that crosses it, each behavior wanted with the check that shows it and constraints by reference. Leave it its test cases and everything inside its own files
  | opus or fable = the problem with its constraints and the decisions made, the check that shows the work done, and which parts of the work warrant delegates of its own. Leave it the approach

## Handing over a drafted prompt

message
  | it hands over a prompt for another reader = make the message the prompt alone and verbatim, fenced only where the prompt itself needs a fence -> put everything else in an earlier message, or hold it until asked
