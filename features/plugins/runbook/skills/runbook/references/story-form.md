# Story form

For every story record you write or test, optimize for a story whose subject is a person and whose Done when someone can observe.

Entered: a pass writes a story record, or tests one.

## The form

A story's text is one sentence, and its Done when names each end state.

```text
As a [person and their role], [in the situation where the need arises], I want [what they do or see], so that [what it lets them do next].
Done when: [an end state someone can observe, with the command, screen, or file that shows it; a second end state where one leaves the story open]
```

Give each part something the executor acts on:

- The person and role decide whose judgment settles a detail the plan left open.
- The situation says what the person holds and lacks at that moment: mid-incident, on a phone, reading a diff they did not write.
- `I want` names what they do or see, in their words, with the mechanism left to the units.
- `so that` is the purpose. A change that satisfies `I want` and defeats `so that` has failed.
- Done when is how the executor knows to stop. The story's check tests each end state it names.

## The subject is a person

Write the story from inside someone's experience. Test each subject: is this someone who is inconvenienced, blocked, or dissatisfied with how things stand? Where the draft names a system, a module, or an agent, ask who meets that system's behavior, and write from there.

| Draft | Rewritten |
| --- | --- |
| As the gauge, I want unique colours per category. | As an engineer glancing under the prompt mid-task, I want each category in a colour of its own, so that I can tell what fills the context without reading the legend. |
| As the API, I want to validate order payloads. | As a shop owner submitting an order from a poor connection, I want a rejected order to say which field to fix, so that I can send it again once. |
| As the main session, I want workers to report status. | As an engineer who started the run and stepped away, I want each lane to end in one message, landed or blocked on a named question, so that I return to a finished trunk or a single decision. |

Where the request names no person, write the person who meets the change, and let the question that confirms the records confirm them. Work with no visible user still has people. Look for them here:

- a refactor or a migration: the maintainer who changes this code next, the reviewer reading the diff
- build, CI, or tooling: the contributor waiting on a check, the engineer on call when it fails
- a library or an API: the developer calling it for the first time, holding only its types and docs
- an agent, a prompt, or a skill: the person who operates the agent and reads what it hands back

## How many

1. Write one story for each topic the request names. Two topics take two stories, even where one person wants both for one purpose. A fix to one behavior carries one story.
2. Add a story for each different person, each different situation, and each different purpose the request names inside one topic.
3. Fold two draft stories into one, keeping the end states of both, only where both describe one topic and the subject, the situation, and the purpose after `so that` are the same in both. Where any one of the three differs, keep both stories.

The count is right when every topic the request names appears in the `I want` of one story or more, and no two stories remain that step 3 joins.

## What a story checks

Each end state a Done when names becomes a check on the whole. Where a check could pass while the `so that` stays unmet, name in the story's check what closes that gap.

Ends: each story record has a person as its subject and an end state someone can observe. Next: the step that sent you here.
