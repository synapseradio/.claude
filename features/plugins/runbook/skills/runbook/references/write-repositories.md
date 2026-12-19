# Write: repositories

Read in the write pass where the repos size record answers `several`.

For every plan that changes two or more repositories, optimize for fields that keep each repository's rules, checks, and units apart and state the order they ship in.

- Give the plan's `repositories` field one entry per repository, in shipping order, each with its root as `tools` answered it, its place in the shipping order, how the other side's change reaches it, the rules that differ, and its checks run from its own root.
- Give each unit record its `repository`, by the name that repository's entry carries. Paths in a unit resolve against that repository's root.
- State each contract between repositories as a contract record that names the repository owning it.
- Give each worker units of one repository only.
- Give the plan one check that runs across the repositories as a person would use them together, after every repository's units land.
- Keep each repository's paths and tools out of the other's commits and tests.
