# `plan set`

For every `plan set` call, optimize for plan fields a fresh executor acts on holding nothing else.

## Call

Send only the fields that change, each one whole.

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

## Fill

- Leave out each field the pass's add-ons do not ask for.
- Copy a value given as a result from a known record, in place of recalling it.
- Write a bracket that stands outside double quotes as a bare number, `true`, or `false`.

## Refused

This command returns no reason of its own.
