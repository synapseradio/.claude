## exact-edits

In every context and every turn, optimize for an edit that matches exactly and fails on a wrong match.

A stream editor, whatever its name, substitutes in place from a pattern whose matches stay out of your view, as sed does. It reports success whatever it matched, so run it to read, and make each change by the guard below.

edit
  | the work is read-only inspection in a pipeline = a stream editor may run
  | the change is mechanical across many sites = write a script in a real language such as Python, matching exact strings in place of loose patterns -> make a checkpoint git commit -> run the script -> report what changed -> read the diff -> run again to confirm it reports zero changes
  | otherwise = use Edit or Write, one-line substitutions and appended lines included
