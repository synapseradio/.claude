# Gather: repositories

Read in the gather pass where the repos size record answers `several`.

For every plan that changes two or more repositories, optimize for a plan that writes down everything that crosses between them.

- Run `tools` once per repository, and hold each repository's tool records apart. Each repository has its own trunk, hooks, and task runner.
- Cut each unit inside one repository, since a unit makes one commit. A change that reaches two repositories is two units with a contract between them.
- Find every contract between repositories: an API route and its payload, a package's exported names and its version, a schema, a shared config key, a file one writes and another reads. Fix each as a contract record.
- Decide the shipping order from those contracts. A provider ships before its consumer, unless the consumer accepts both the old form and the new one; then either order holds, and the plan says which removal ends the overlap. Each unit lands on its own repository's local branch as soon as its check passes, whatever the shipping order.
- Find how one repository receives another's change: a published version, a pinned commit, a linked checkout. Where that step needs the other repository's shipped change, it is a shipping step. Otherwise it is a unit of its own, owned by the consuming repository.
- Read each repository's contribution rules. Branch names, commit forms, and review requirements differ between them.
