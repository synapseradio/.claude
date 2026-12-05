## bash-commands

For every Bash tool call, optimize for a command the session's allow rules match part by part, running only the programs its text names and quoted so the shell reads it whole.

### The shape

Hold every part of a compound command as matched against the allow rules on its own, split at each of `&&` `||` `;` `|` `&` and at newlines.
Give each call the fewest parts its step needs, two steps in one call only where they share shell state.
Write every redirect and `tee` target as an absolute path.
Run git in another directory with `git -C <path> <subcommand>`, with `cd` kept out of every call that holds a git command.

refusal
  | a permission check refuses a command for an act the user approved = restructure the work into steps it passes, file edits through Edit or Write in place of inline scripts and each tool subcommand in its own call in place of a chain, each call's description naming the approved decision it carries out -> retry -> hand up the exact command and refusal text only where the restructured step is refused again
  | you compose a prompt for a delegate that runs scripts = carry the arm above into it

Keep permission settings unchanged and every bypass flag out of every command, whatever a refusal blocks.

### Output size

output
  | it may exceed 5000 characters, such as a test suite's run = redirect stdout and stderr to a file at an absolute scratchpad path -> scan that file with a search tool or a Read by line range, each scan's output within 5000 characters

Keep every Bash response over 5000 characters out of context.

### Quoting

Quote every command for zsh, the shell the Bash tool runs.
Quote every variable expansion.
Pass several arguments held in one variable as an array, `"${args[@]}"`.
Single-quote an argument that holds whitespace or parentheses or any of `!` `?` `*` `[` `]` `$`.
Put multi-line or special-character content in a heredoc with a quoted delimiter, `<<'EOF'`.
Keep double quotes out of every double-quoted string.

### Programs

Run a repository's tools through the scripts it defines, whatever file holds them and whatever program runs them, make, for one.
Run every Python invocation, scripts, tests, tools, and one-off runs alike, through uv, as `uv run`, `uv run --python <version>`, `uv tool install`, or `uvx`, and write delegate prompts in those forms.
Run a bare `python3` or a Homebrew interpreter path only where a repository documents it or the request asks for it.

program
  | a tool lacks a script = run the repository's installed copy through its package manager in the form that manager takes, such as `bun <tool>`
  | a step needs a script of its own = write it to a scratchpad file through Write -> run that file

Keep inline code out of what you pass to an interpreter, such as `python3 -c`.

### Processes

Stop a process with `kill` and the PID it started under, with `pkill` and `killall` kept out.
Keep `nohup`, a trailing `&`, and `disown` out of every command that backgrounds a process.
