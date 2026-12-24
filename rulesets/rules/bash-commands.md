## bash-commands

For every Bash tool call, optimize for a command the session's allow rules match part by part, running only the programs its text names and quoted so the shell reads it whole.

### The shape

The allow rules read a compound command in parts, split at each of `&&` `||` `;` `|` `&` and at newlines, and each must match on its own. So give a call the fewest parts its step needs, two steps in one only where they share shell state. Redirect and `tee` targets are absolute paths. Git takes its directory as an argument, `git -C <path> <subcommand>`, so `cd` stays out of every call that holds git.

refusal
  | a permission check refuses a command for an act the user approved = the act is still approved, so change its form: file edits through Edit or Write in place of inline scripts, each tool subcommand in its own call in place of a chain, each call's description naming the approved decision it carries out -> retry -> hand up the exact command and refusal text only where the restructured step is refused again
  | you compose a prompt for a delegate that runs scripts = carry the arm above into it

Permission settings are the user's. Whatever a refusal blocks, they stay unchanged and commands go without bypass flags.

### Output size

What a command prints stays in your context, so one response adds at most 5000 characters. Where it may print more, as a test suite does, redirect stdout and stderr to a file at an absolute scratchpad path. Then scan it with a search tool or a Read by line range, each scan within 5000 characters.

### Quoting

Quote every command for zsh, which stops on an unmatched glob that bash passes along.

- Every variable expansion is quoted. Several arguments in one variable are an array, `"${args[@]}"`.
- An argument holding whitespace, parentheses or any of `!` `?` `*` `[` `]` `$` is single-quoted.
- Multi-line or special-character content goes in a heredoc with a quoted delimiter, `<<'EOF'`.
- A double-quoted string holds no double quotes.

### Programs

A repository's scripts run its tools the way its maintainers do, so use those, whatever holds or runs them, a Makefile for one. For a tool without one, run the installed copy through the repository's package manager, in the form that manager takes, such as `bun <tool>`.

All Python runs through uv, one-off runs included: `uv run`, `uv run --python <version>`, `uv tool install` or `uvx`. Delegate prompts use those forms too. Run a bare `python3` or a Homebrew interpreter path only where a repository documents it or the request asks for it.

Inline code, such as `python3 -c`, hides what it runs from the allow rules, so any code a step needs goes in a scratchpad file, written through Write, then run.

### Processes

Stop a process with `kill` and the PID it started under. `pkill` and `killall` go by name, which another agent's process may share, so leave them out. The Bash tool backgrounds commands itself, so `nohup`, a trailing `&` and `disown` stay out.
