# Repository block

One block per repository the plan changes, in shipping order, where the repos size record counts 2 or more repositories. Run `runbook tools --repo PATH --runbook DIR` once per repository, with a path inside it; the `repository` object it prints holds the root and the trunk, and its `jobs` object the hooks and the task runner.

Replace each square bracket with what it describes. Every line is required; a line with nothing to state says "none".

## Repository block template

```markdown
### Repository [name]

- root: [the repository's root, by absolute path, as `runbook tools` printed it; entry paths in this block resolve against it]
- trunk: [its trunk as `runbook tools` printed it, and the trunk commit at planning]
- ships: [its place in the shipping order, the repository that ships after it, and the contract that sets that order; its units land locally regardless of that order]
- provides: [each cross-repository contract it owns, by the name the Contracts section uses]
- consumes: [each cross-repository contract it builds against, and how the other side's change reaches it: a published version, a pinned commit, a linked checkout]
- rules: [branch naming, commit form, and review requirements that differ from the other repositories]
- checks: [each command, run from this root, with its result on the trunk as it stands and the date it was run, written as YYYY-MM-DD]
- workers: [the agents that work here and nowhere else]
- work:
  [its units in wave order, as unit entries or lane entries that name their run-book files]
```
