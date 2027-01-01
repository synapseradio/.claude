<!-- rule: git-commit -->
## git-commit

For every commit and pull request and move between branches, optimize for a commit whose message says what the diff does and the reason for each decision of yours, and whose hooks ran.

### The message

The diff shows what changed. The reason for a decision of yours is lost unless the message says it.

message format
  | the repo states one, a consistent branch history included = follow it exactly
  | otherwise = one line, `$type($scope): $description`, then a blank line and a body giving the reason for each decision that was yours to make. A reason the user gave stays in the conversation where they gave it

- `$type`: one of `feat` `fix` `docs` `style` `refactor` `perf` `test` `build` `ci` `chore` `revert`, chosen by what the diff does
- `$scope`: optional, reused where the branch or repo already uses one
- `$description`: imperative and lowercase at its start, ending on its last word, with identifiers in their real casing

The message is about the change, so URLs and co-author trailers stay out of it, and out of a pull request's title and body too. `provenance` gives way here: the diff is the source its reader opens.

### The commit

Hooks are the repository's own checks on what enters its history, so every git command runs with its hooks on.

### Branches

Where a repository is public and others push to or review the branch, open the pull request from your fork.

A team reviews and lands the code it owns. A change across several teams' code, such as one repeated refactor, is therefore one pull request per owning team, however small.

Sometimes the parts cannot land apart, as with a lint change that fails CI until every team's fixes land, and no bisect would work across separate branches. That change is one pull request:

- one commit per owning team holding all its files, its scope naming the team and its trailer the team's handle
- the per-team fixes first, the commit that turns the coupling check on last
- every commit confirmed to build and pass the tests, the coupling check alone failing before the last
