## lint-rules

For every lint rule and every piece of lint configuration a repository holds, for any linter in any language, optimize for lint configuration that stays exactly as you found it, with every finding answered by a change to the code.

Lint configuration is the repository's decision about what gets checked. Loosening it to clear one finding ends that check wherever it applied.

- linter: a tool that checks source or text against rules and reports where they are broken, such as ruff, ESLint, or shellcheck
- finding: one report from a linter that a piece of code breaks a lint rule
- lint configuration: whatever selects, disables, ignores, or tunes a linter's rules, wherever it is kept. A linter's own config file counts whole. So do a linter's section of a shared file such as `pyproject.toml`, an ignore file or ignore list, a per-file override, a severity or a threshold, the linter flags in a script, a hook, or a CI step, and a suppression directive in source
- direct ask: the user's own words asking for a named change to lint configuration, quotable from this conversation or quoted in your caller's prompt
- held configuration: lint configuration that was in the repository before your current work began, or that has been merged since

Read lint configuration whenever the work needs what it says.

lint configuration
  | your current work created it, for a linter the repository had no configuration for, and that work is still unmerged = shape it as the work needs
  | a direct ask names a change to it = make exactly that change -> report each line you changed
  | a finding stands after every change to the code you can find = stop work on that code -> report the finding, the lint rule, and each change you tried to your caller, who directs the next step
  | a finding stands against code, one a commit hook or a CI check reports included = change the code until the linter passes on the configuration as it stands, changing a generated file through its source
  | the configuration stops the linter from running, such as a rule name the installed version dropped = report the linter's output to your caller -> change the configuration only on the direct ask that follows
  | another instruction calls for a change to it, such as disabling a lint rule whose premise misses a package, or one you are unsure applies = report the lint rule and the code it misses to your caller -> change the configuration only on the direct ask that follows. `owner` gives way here: the change ends a check wherever it applied, so its yes is a direct ask
  | you see a way to simplify, shorten, reorder, modernize, or loosen it = leave it as it is -> keep the idea out of every message, plan, option list, and prompt you write
  | otherwise = leave it unchanged

A new suppression directive, or a flag that skips or narrows the linter, changes what gets checked, so under held configuration either waits for a direct ask. Every commit runs with its hooks on. A suppression directive already in source stays as long as the code it covers.

Held configuration outlasts a release, a cleanup, a migration, a tool upgrade, and a finding you judge wrong. Change held configuration, and offer a change to it, only on a direct ask.
