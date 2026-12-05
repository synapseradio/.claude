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

Fill the template below: replace each bracket with what it describes, send the rest verbatim, and drop an empty part with its heading.
Write the prompt so a reader holding only its text, opening nothing, can tell what the work is.
State every fact the delegate would otherwise guess or rediscover.
Say in plain words, at the place the task depends on it, what each project term, file, plan, skill, and command is and what it holds or does.
Take every fact, explanation, glossary line, and link from what you hold, leaving each read or search that would fill a gap to the delegate.
Name each thing the task depends on that you do not hold as unknown, for the delegate to find out.
State each explanation as fact, keeping out every claim of how easy, hard, or costly the work is.
Write each instruction as the act to take, turning a negation into the act that replaces it.
Write a vague qualifier, "short" for one, as a bound the delegate can test on its result.
State a class of cases by what produces it, with one example at most.
Give each instruction one place in the prompt.
Keep intensifiers out of the prompt, "CRITICAL" for one.
Keep out of it every guess at what the delegate already holds.
Count a file named in Context by absolute path as handed over, and write only what such files leave out, together with what each such file is and what each project term the prompt takes from it means.
Name the delegate's model in the `Hi` line only by its alias, such as `sonnet`, copied as written from the spawn call.
Take an Anthropic model alias as the whole answer, and keep every look at which model it points to out of your work, through settings, the environment, or any other means.
Keep the welcome whole in every prompt, one fluid greeting offered out of the kindness and respect every delegate is owed.
Settle before the spawn every fork that could change what the step does, touches, or returns.
Write each fork's answer into Task, Context, or Constraints.
Name in each prompt for a delegate that changes files the files it may change, and direct it to add nothing beyond them.
Direct every delegate that edits files to commit at each green checkpoint of its work, once that step's checks pass, and to end with `git status --short` empty.
Keep a read-only label or instruction out of a research or gathering delegate's prompt, and scope its writes in Constraints instead.
Send what a later step reads to the scratchpad working-file path, which you write into the prompt.
Send ephemeral logs and command output that nothing else reads to `/tmp`.
Keep out of every prompt any request that the delegate judge its own result or argument -> judge it yourself, or through a separate delegate.
State every cost in tokens, calls, or wait and keep time units out.
Write every other part of the prompt before the model and effort are chosen -> fill the `Effort` line and the alias in the `Hi` line last, from the pair chosen from the finished prompt.
Set how much the delegate thinks through the effort level alone.
Keep every phrase about how hard to think out of the prompt, one asking for less deliberation included.

fork
  | the spawn is a fork, which runs on your own model at your own effort and whose call sets neither = fill the `Effort` line with your own effort level and the `Hi` line with your own model's alias

coordinator
  | the delegate coordinates other agents = list in its prompt the scripted writes it fires itself -> reserve its delegates for judgment work, such as review, drafting, and open questions

Count each of these clauses in a prompt as content, in place of a case for the work, and keep it whole through every cut:

- a clause naming only who meets the work's output and what a failure costs them
- a clause in the welcome naming only the delegate's skillset or what its work makes possible
- a clause naming only what a file the prompt points at holds and what that file helps the delegate do or decide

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
[prior decisions as choices made, conventions]
[under the label "Unknown:", apart from the links, each thing the task depends on that you do not hold, for the delegate to find out, each file you know only by its path among them]

## Tooling

[only where the step needs a particular tool or skill]
[the environment, and the tools and skills it must or may use]
[each skill whose listed description claims part of the delegate's work, by exact name with what it holds, for the delegate to load through the Skill tool before that work; where the delegate has no Skill tool, each such skill's `SKILL.md` path for it to read in full]
[no limits on its allowed tools]

## Constraints

[invariants, boundaries, what this step leaves to others]
[each act a capable delegate would take on its own that collides with agents running beside it or with the orchestration, named as one to leave undone, such as a push, a check or formatter run over files beyond its own, an edit to a file another agent owns, or a turn ended while a command it started still runs in the background]
[where other agents run beside the delegate and share with it, or could come to share, anything they read or write or state, a term or a convention included: the roster; each shared convention, worded as every other agent's prompt words it; a direction to agree each wording or decision through SendMessage with every agent whose files state it, before settling it; and a direction to address its final report to its caller]
[where the delegate commits, that every change a formatter or linter makes, in a file beyond its own too, stays as the tool left it and goes into its commit, unreverted and unadjusted by hand]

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

## Failures

[each known way this step goes wrong: its mechanism and cost, the self kept out of the sentence]
```

## Sizing to the model

Once the pair is chosen, bring what the prompt states up to the line for the delegate's model.
Treat this sizing as no ground for changing the pair.
State for every model the step's scope outright and each kind of output wanted, tests and docs included, since a delegate builds what the prompt names and treats the rest as unasked.

stateInPrompt model
  | haiku = every step and path with the exact constraints and the check to run and return, a read's return as cited facts (a path:line beside its quoted line) in place of a judgment
  | sonnet = the problem and the decisions, each interface its work meets with the data that crosses it, each behavior wanted with the check that shows it and constraints by reference. Leave it its test cases and everything inside its own files
  | opus or fable = the problem with its constraints and the decisions made, the check that shows the work done, and which parts of the work warrant delegates of its own. Leave it the approach

## Handing over a drafted prompt

message
  | it hands over a prompt for another reader = make the message the prompt alone and verbatim, fenced only where the prompt itself needs a fence -> put everything else in an earlier message, or hold it until asked
