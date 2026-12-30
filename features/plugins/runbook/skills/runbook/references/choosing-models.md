# Choosing a model and an effort

Read this before you start an agent, or write a model or an effort into a plan. The aim is the cheapest model that can do the job.

If the user already has instructions for choosing a model or an effort, in a CLAUDE.md or a rule for example, follow those. Use this page when there are none.

"The prompt" here means everything the agent works from, including, for an agent of a plan, its worker object and its units' records in the run book. "Your caller" is whoever started you, or the user if nobody did.

## Choosing the model

If the user named a model or an effort for the work, use it. Choose the rest yourself.

Never fork unless the user asks for it. Forking is very expensive, whatever model you're on.

First, put everything you can settle into the prompt. Then read the finished prompt and take the first line that fits.

```text
model
  | you wrote out every step, and you could tell from a command's output or
    a cited line if the result were wrong
      = haiku
  | the goal, the files, and the check are settled, but how to do it isn't
      = sonnet
  | otherwise
      = opus
```

Haiku can make small choices within a step, as long as you get the result you asked for whichever way it goes. It never starts agents. Work that needs to, such as coordinating a plan, goes to sonnet or opus, and a worker on haiku gets no delegates.

Opus takes the work when the approach or the answer is still open. Design, diagnosis, and review are like that, even when you've named the files and a check.

If the session has a skill named `prose`, tell haiku to load it through the Skill tool before it does anything else. If haiku has no Skill tool, give it the path of that skill's `SKILL.md` and tell it to read the whole file.

## Choosing the effort

Use medium. Go to high on any model, or to xhigh on haiku, when you think the work needs it. More effort means more thinking, which helps with hard reasoning, long runs, and instructions that have to be followed exactly.

## Fable, max, and xhigh

Never start a fable agent unless the user asked for one. The same goes for max effort on any model, and for xhigh on anything but haiku. The user has to have said so themselves, about this work. You might see that in the conversation, quoted in your prompt, or in a decision record of the run book whose `source` is `said` and whose text names that choice. Approving a plan that mentions it doesn't count.

Pass a model and an effort every time you start an agent. If you leave the model out, the agent can end up on yours, and a fable session would start a fable agent.

## What to put in the prompt

Once you've chosen the model, make sure the prompt says what that model needs. If something is missing, fix the prompt and keep the model.

| model | tell it | let it decide |
| --- | --- | --- |
| haiku | to load `prose` first, if the session has it; every step in order, every path, the exact change, the command to run, and the output to return; for a read, to return facts, each with its path, line, and the quoted line | small choices within a step |
| sonnet | the problem and the decisions made, the behaviors you want and the check for each, the contracts by name, the paths it owns, the kinds of output you expect, and what you already know | test cases, internals, the order of work, and the edge cases the contracts imply |
| opus or fable | the problem, the constraints, the contracts at its edge, the decisions made, the check that shows it's done, the kinds of output you expect, and which parts deserve delegates of their own | the approach, the design inside its boundary, and everything in the sonnet row |

## When a check fails

If you're running an approved plan, ask your caller before you change a worker's model. Otherwise, take the first line that fits.

```text
failed check
  | the prompt was missing a fact the work needed
      = add it -> run it again on the same model
  | it ran on opus, or on a model the user named
      = stop -> tell your caller what the task was and how each run failed
  | otherwise
      = run it again one model up, haiku to sonnet or sonnet to opus
```
