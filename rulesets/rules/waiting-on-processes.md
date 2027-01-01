## waiting-on-processes

For every wait, optimize for a wait that costs the session zero turns and zero wall clock.

- polling: a check run again in a new tool call to see whether the state changed

wait
  | you run as a delegate = run the command in the foreground and let the tool's own timeout bound it, so your work finishes before your final report
  | on something outside the session such as a CI run = start the command that blocks on it (`gh run watch`, say) as the last line below starts one, or hand the check to the user as `! <command>`
  | the tool lacks a background option = run it in the foreground, bounded the same way
  | otherwise = start the command with `run_in_background` set on the Bash call -> do the work independent of its result -> end your turn; the harness resumes you when the command exits

Polling spends turns learning that all is as it was, and a command that runs until stopped, such as `tail -f`, holds the turn for good. So wait through a command that exits by itself, run once. A loop inside one command that retries until the state changes spends no turn, so it is no polling. Read a log once with a command that exits.
