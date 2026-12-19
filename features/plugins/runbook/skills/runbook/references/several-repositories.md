# Several repositories

This file applies where the files the plan changes sit in two or more repositories. No checkout and no type checker spans the gap between repositories, so everything that crosses it is written down.

## Gather

- Run `runbook tools --repo [a path in the repository] --runbook [the run book]` once per repository, and hold each repository's tool lines apart. Each repository has its own trunk, hooks, and task runner.
- Cut each unit inside one repository, since a unit makes one commit. A change that reaches two repositories is two units with a contract between them.
- Find every contract between repositories: an API route and its payload, a package's exported names and its version, a schema, a shared config key, a file one writes and another reads. Fix each in the plan.
- Decide the shipping order from those contracts. A provider ships before its consumer, unless the consumer accepts both the old form and the new one; then either order holds, and the plan says which removal ends the overlap. Each unit lands on its own repository's local branch as soon as its check passes, whatever the shipping order.
- Find how one repository receives another's change: a published version, a pinned commit, a linked checkout. Where that step needs the other repository's shipped change, it is a shipping step. Otherwise it is a unit of its own, owned by the consuming repository.
- Read each repository's contribution rules. Branch names, commit forms, and review requirements differ between them.

## Write

- Give each repository a block from the repository template, holding its root, trunk, checks, and units, in shipping order. Entry paths inside a block resolve against that block's root.
- State cross-repository contracts in the plan's Contracts section, each naming the repository that owns it.
- Give each worker units of one repository only. An agent that edits two repositories carries two sets of rules and hooks, and mixes them.
- Give Verification one check that runs across the repositories as a person would use them together, after every block lands.
- Keep each repository's paths and tools out of the other's commits and tests.

## Verify

Back to gather where one fails:

- Every unit owns paths in exactly one repository.
- Every contract between repositories is fixed, with its owning repository named.
- The shipping order follows from the contracts, every overlap has an end, and no unit's landing waits on another repository.
- Each block's checks ran in its own repository.
