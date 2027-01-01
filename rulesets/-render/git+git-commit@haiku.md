<!-- rule: git-commit variant: haiku -->
## git-commit

For every commit and commit message, optimize for a commit whose message says what the diff does and why and whose hooks ran.

### The message

message format
  | the repo states one, a consistent branch history included = follow it exactly
  | otherwise = one line, `$type($scope): $description`, then one blank line, then a body saying why the change happened, for the decisions that were yours to make

- `$type`: one of `feat` `fix` `docs` `style` `refactor` `perf` `test` `build` `ci` `chore` `revert`, chosen by what the diff does
- `$scope`: optional, reused where the branch or repo already uses one
- `$description`: imperative and lowercase at its start, without a trailing period, with identifiers in their real casing

Leave URLs and co-author trailers out of every message. `provenance` gives way here: the message is about the change, and the diff is the source its reader opens.

### The commit

Hooks are the repository's checks. Leave `--no-verify` out of every command.
