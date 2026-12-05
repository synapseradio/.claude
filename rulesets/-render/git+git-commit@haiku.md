<!-- rule: git-commit variant: haiku -->
## git-commit

For every commit and commit message, optimize for a commit whose message says what the diff does and why and whose hooks ran.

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
