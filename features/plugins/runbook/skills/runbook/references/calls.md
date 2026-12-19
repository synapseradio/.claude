# Calls

For every `runbook` call you make, optimize for one call whose data a person can read and whose answer you act on from its first line.

Entered: before your first `runbook` call.

## Terms

- `runbook`: the command prefix, which the file or the prompt that sent you here gives in full
- `[rb]`: the run book's absolute path

## The call

- Before the first call of a command, read its reference in this directory: the command's words joined by hyphens, as `record-add.md` for `record add`. Read it once per context.
- Pass data as one JSON object through a heredoc with a quoted delimiter.
- Pass the run book as `--runbook [rb]` on every command but `open`.
- Where the harness refuses a call that carries a heredoc, write the same text to a file under `/tmp` with your file-writing tool, and pass `--from [that file]`.
- Supply and read a run book's content through these commands alone, and keep your file-writing tool out of the run book. Use your own file tools for files outside the run book.
- Where you start an agent that runs a `runbook` command, put the prefix in full in its prompt, and this directory's absolute path where it reads a reference.

The call form:

```bash
runbook [command] --runbook [rb] <<'JSON'
[one JSON object, from the command's reference]
JSON
```

## The response

Read the first line of every response, and take the first arm that fits.

```text
response
  | ok reads true
      = act on its fields as the command's reference says
  | the same command has answered with ok false after two repairs
      = stop -> send whoever started you the call and its last response
  | otherwise
      = read refused/[the response's reason].md in this directory -> do
        what it says
```

Every reason has one file under `refused/`, named for it. A command reference's Refused part lists the reasons that command adds to the ones any command can return.

Ends: you hold the call form and the response guard. Next: the step that sent you here.
