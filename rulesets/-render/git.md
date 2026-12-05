<!-- rule: git-commit -->
## git-commit

For every commit and pull request and move between branches, optimize for a commit whose message says what the diff does and why and whose hooks ran.

### The message

message format
  | the repo states one, a consistent branch history included = follow it exactly
  | otherwise = open on one line of the form `$type($scope): $description`, then a body after one blank line saying why the change happened for the decisions that were yours to make

- `$type`: one of `feat` `fix` `docs` `style` `refactor` `perf` `test` `build` `ci` `chore` `revert`, chosen by what the diff does
- `$scope`: optional, reused where the branch or repo already uses one
- `$description`: imperative and lowercase at its start, without a trailing period, with identifiers in their real casing

Keep URLs and co-author trailers out of every message.

### The commit

Keep `--no-verify` out of every command.

### Branches

fork
  | the repository is public and others push to or review the branch = open the pull request from your fork

teams
  | a change touches code more than one team owns and its parts cannot land apart, so a working bisect across separate per-team branches is out of reach, as with a lint change that fails CI until every team's fixes land = one pull request with one commit per owning team holding all its files, each commit's scope naming the team and its trailer the team's handle -> order the per-team fixes first and the commit that turns the coupling check on last -> confirm every commit builds and passes the tests, the coupling check alone failing before the last commit
  | a change touches code more than one team owns, a repeated refactor swept across their code for one = one pull request per owning team, and treat a pull request's small size as no ground for folding it into another
