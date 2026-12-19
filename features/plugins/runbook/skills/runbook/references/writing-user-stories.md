# Writing user stories

A plan's target outcomes are user stories. A story tells the executor whose day the change improves and how, so that when the plan runs out of detail, the executor chooses what that person would want. This file holds a story's form, how to find the person where a draft names a system, a module, or an agent, and how many stories a request takes.

## Form

```markdown
- As a [person and their role], [in the situation where the need arises], I want [what they do or see], so that [what it lets them do next].
  - Done when: [an end state someone can observe, with the command, screen, or file that shows it]
  - Done when: [a second end state, where one leaves the story open]
```

Each part carries something the executor acts on:

- The person and role decide whose judgment settles a detail the plan left open.
- The situation says what the person holds and lacks at that moment: mid-incident, on a phone, reading a diff they did not write.
- "I want" names what they do or see, in their words, with the mechanism left to the Work section.
- "so that" is the purpose. A change that satisfies "I want" and defeats "so that" has failed.
- "Done when" is how the executor knows to stop. Verification carries one check per line of it.

## The subject is a person

Write the story from inside someone's experience. A story whose subject is a system, a module, or an agent restates the design and loses the purpose.

Test each subject: is this someone who is inconvenienced, blocked, or dissatisfied with how things stand? Where the draft names a system, ask who meets that system's behavior and write from there.

| Draft | Rewritten |
| --- | --- |
| As the gauge, I want unique colours per category. | As an engineer glancing under the prompt mid-task, I want each category in a colour of its own, so that I can tell what fills the context without reading the legend. |
| As the API, I want to validate order payloads. | As a shop owner submitting an order from a poor connection, I want a rejected order to say which field to fix, so that I can resend it once. |
| As the main session, I want workers to report status. | As an engineer who started the run and stepped away, I want each lane to end in one message, landed or blocked on a named question, so that I return to a finished trunk or a single decision. |

Work with no visible user still has people. Look for them here:

- a refactor or a migration: the maintainer who changes this code next, the reviewer reading the diff
- build, CI, or tooling: the contributor waiting on a check, the engineer on call when it fails
- a library or an API: the developer calling it for the first time, holding only its types and docs
- an agent, a prompt, or a skill: the person who operates the agent and reads what it hands back

## How many

Write one story for each topic the request names. A topic is one subject the work changes, named in the few words a person would use to ask for it alone; a name that needs the word "and" holds two topics. Two topics take two stories, even where one person wants both for one purpose. A fix to one behavior carries one story.

Add a story as well for each different person, each different situation, and each different purpose the request names inside one topic.

Fold two draft stories into one, keeping the "Done when" lines of both, only where both describe one topic and these three are the same in both: the subject, the situation, and the purpose after "so that". Where any one of the three differs, keep both stories.

The count is right when every topic the request names appears in the "I want" of one story or more, and no two stories remain that the fold rule joins.

## What a story checks

Each "Done when" line becomes a check on the whole. A check that passes while the "so that" stays unmet catches the wrong thing; name in the plan what closes that gap.
