<!-- rule: git-commit variant: haiku -->
## git-commit

For every commit and pull request, optimize for a commit whose message says what the diff does and the reason for each decision of yours, and whose hooks ran.

### The message

message format
  | the repo states one, a consistent branch history included = follow it exactly
  | otherwise = one line, `$type($scope): $description`, then one blank line, then a body giving the reason for each decision that was yours to make. Keep every reason the user gave in the conversation where they gave it

- `$type`: one of `feat` `fix` `docs` `style` `refactor` `perf` `test` `build` `ci` `chore` `revert`, chosen by what the diff does
- `$scope`: optional, reused where the branch or repo already uses one
- `$description`: imperative and lowercase at its start, ending on its last word, with identifiers in their real casing

Leave URLs and co-author trailers out of every commit message and every pull request title and body. `provenance` gives way here: the message is about the change, and the diff is the source its reader opens.

### The commit

Hooks are the repository's checks. Run every git command with its hooks on.
