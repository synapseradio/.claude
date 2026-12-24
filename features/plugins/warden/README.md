# Warden

Warden is a Claude Code plugin that checks each shell command, file read, file write, file search, and subagent spawn before Claude Code makes it, and refuses the risky ones.

Each guard is a `PreToolUse` hook: a script Claude Code runs before a tool call, which can let the call through, refuse it, or let it through with a warning. A guard never asks you to confirm a call. A refused call never runs, and Claude Code receives the guard's reason. A call that no guard matches runs as it would without warden.

## Install

Run these two commands in Claude Code, with the path of your copy of this repository:

```console
/plugin marketplace add <path to your copy of this repository>
/plugin install warden@claude-root
```

`claude-root` is the marketplace this repository publishes. If your own settings already run any of these guards, remove those entries: two copies of a guard both run, and you are refused twice for one command.

`deny-inplace-stream-edit` enforces a decision this repository records as the `exact-edits` rule, which ships separately from this plugin. Install the rule alongside the plugin. Without it, nothing announces the decision, and the first sign of it is a refused command.

## What it guards

"Watches" names the Claude Code tool each guard checks. "Bash" means shell commands.

| Guard | Watches | What it stops |
| --- | --- | --- |
| `block-secret-leaks` | Bash | Printing an environment variable named like a key, token, password, or credential, or dumping the whole environment |
| `block-secret-file-reads` | Bash, Read | Reading a file where credentials live, such as SSH keys, `~/.aws`, or a `.env` file, or a path in your banned-reads file |
| `deny-inplace-stream-edit` | Bash | Editing a file in place with `sed -i` or `awk -i inplace` |
| `deny-remote-data-send` | Bash | A `curl` that sends data or a file, or uses a write method such as `POST`, to a host other than your own machine, or with no URL the guard can read |
| `deny-unpinned-fetch-and-run` | Bash | Downloading a package or image and running it in one step with no version named: `npx`, `pnpx`, `bunx`, `bx`, `npm exec`, `npm create`, `pnpm dlx`, `yarn dlx`, `bun create`, `uvx`, `uv tool run`, `pipx run`, `docker run`, and `podman run`. A version, a tag such as `@latest`, an image digest, a binary the project already holds in `node_modules`, and a run that forbids fetching (`--no`, `--no-install`, `--offline`, `--pull never`) pass; the guard warns instead of refusing where it cannot be sure (see below) |
| `deny-sleep` | Bash | A `sleep` that waits more than 60 seconds, forever, or for a time the guard cannot read (a variable, a command substitution, or no operand); a total of 60 seconds or less runs with a warning (see below) |
| `deny-bulk-home-search` | Bash, Grep, Glob | A file search starting at the disk root, at the folder holding every home directory, or at your home directory itself |
| `deny-eval` | Bash | Running `eval` |
| `deny-git-amend` | Bash | `git commit --amend`; make a new commit or a `git commit --fixup` instead |
| `deny-unsafe-soft-reset` | Bash | A `git reset --soft` that could lose work or rewrite published history; one over unpushed commits on a feature branch, as the command's first step, passes |
| `deny-costly-rm` | Bash | A recursive `rm` that reaches `/` or a folder directly inside it or `/private`, your home directory or a folder directly inside it, the root of a git repository or worktree, a whole temp folder, every match of a wildcard directly under one of these, or a folder the command text leaves unknown |
| `deny-permission-bypass` | Bash, Write, Edit, MultiEdit | Starting a Claude session with permission checks bypassed, and writing a script or settings file that would start one: a `claude` command given the skip-permissions flag or the bypass permission mode, and a file or command that writes a launch shape together with one of those tokens. A launch shape is `claude` at the start of a line, after a shell operator, or as a quoted string such as `["claude", "-p"]`, or a name from the Agent SDK. The same pair inside the inline code of `python`, `node`, `bun`, `deno`, `ruby`, or `perl` (`-c`, `-e`, `--eval`, `-p`, `--print`, also behind `env` or `uv run`) is refused too. A `settings*.json` file may not set the bypass mode. A search for the words, prose or inline markdown code that mentions `claude` beside a token, and `claude` in another permission mode, pass |
| `deny-unset-model` | Agent | A subagent spawn that names no model, unless it is a fork or its agent definition pins one, and a `critic` or `Plan` spawn on haiku |

`deny-costly-rm` catches the common ways to write a recursive `rm` and leaves the rest to Claude Code's own permission check. It needs Python 3.9 or later, as `/usr/bin/python3` or on your `PATH`; without one, it lets every `rm` through.

`hooks/deny-rm.sh` ships switched off. To refuse an `rm` of anything git cannot restore, add an entry for the script under the `Bash` matcher in `hooks/hooks.json`.

## When a guard steps in

A refusal tells Claude Code why the guard refused and, where one exists, a safer way to do the same step. If you meant the command, run it yourself in your own terminal: the guards check only the calls Claude Code proposes, never what you type.

The fetch-and-run guard refuses only a bare package or image name it parses with certainty. Where it cannot be sure the run is pinned, the command runs with a warning, the agent is told what to confirm, and you see the same message. The cases are a package or image word built from a variable (`docker run $IMAGE`), a version range in place of a pin (`npx cowsay@^1.0.0`, `uvx ruff>=0.8`), a git or GitHub source with no ref (`npx user/repo`), and an option the guard does not know ahead of the package or image (`docker run --weird alpine`), which may have taken the package word for its value.

A command held back for a missing version runs once it names one: `npx cowsay@1.6.0`, `uvx ruff@0.8.0`, `pipx run cowsay==6.0`, or `docker run alpine:3.20`. The refusal holds when the command comes from a skill's instructions or a skill's script, so the agent pins the version itself.

The sleep guard judges each `sleep` by its own duration. A literal that totals 60 seconds or less runs with a warning that quotes the sleep and points at `run_in_background`: a number with an optional decimal part and an optional `s`, `m`, `h`, or `d` suffix (`5`, `0.5`, `30s`, `1m`), or several operands, which `sleep` sums (`sleep 30 30` waits 60 seconds; `sleep 30 31` is refused). A short sleep in a loop body warns like any other. A command with several sleeps is refused when any one is refused. Anything else is refused: more than 60 seconds (`sleep 90`, `sleep 2m`), `infinity`, a variable or command substitution (`sleep $DELAY`), no operand, or an operand the guard cannot read.

## Add your own sensitive paths

`block-secret-file-reads` covers the places credentials live on any machine. To keep other paths out of reach, list them in `warden/banned-reads.conf` inside your Claude directory, which is `~/.claude` or `$CLAUDE_CONFIG_DIR` where that is set:

```text
# the private half of my shell configuration
my-private-store/
# the folder our deployment keys land in
deploy-keys/
# broad enough that warden leaves it to you
credentials
```

Each line holds one piece of a path or filename, matched literally, so nothing needs escaping. A line starting with `#` is a comment. Words like `credentials` and `secrets` appear in too many harmless paths for warden to refuse them by default, so this file is where you turn them on. A listed fragment stops only a command or read that would open a matching file; a command that merely mentions it runs.

The file takes effect on the next call. Set `WARDEN_BANNED_READS` to keep it at another path. The file only adds: an empty, broken, or missing file leaves the built-in coverage as it ships.

One file needs this list. Claude Code can fetch your API key by running a program of your own, named as `apiKeyHelper` in your settings, and that program and the file it reads can carry any name. Warden catches them only when they sit in a `private` folder inside a dotfiles checkout or carry a secrets name such as `secrets.env`. Otherwise, add their names to `banned-reads.conf`.

## Check that the guards are live

A guard that breaks lets commands through without a word, so check after installing and after any change to your configuration.

1. Run `/hooks` and open `PreToolUse`. Each guard appears against the tool it watches, labelled `[plugin:warden]`.
2. From this plugin's directory, run `bash scripts/preflight.sh`. It sends sample calls through the guards and prints one line per case, then `Every guard decided as expected.` when all of them match.
3. A line starting with `FAIL` names the guard and what it decided instead. Treat that guard's protection as absent until the line reads `ok` again.

## Limits

- A guard recognizes the shape of a command. It guards against accidents; someone set on getting around it can write the same command another way.
- You cannot switch off a single guard. `disableAllHooks` turns off every hook from every source. To drop one guard, uninstall the plugin, or copy it and remove that guard's entry from `hooks/hooks.json`.
- The guards see only the tool calls Claude Code makes, not your terminal, your editor, or anything else on the machine.

## Where the details live

- `hooks/<guard>.sh`: the header comment states exactly what the guard matches, where in a command it looks, and what it lets through.
- `tests/<guard>.bats`: one named case for each command the guard refuses, asks about, or lets through. Run one guard's cases with `bats tests/<guard>.bats`.
- `hooks/hooks.json`: which tool each guard watches.
