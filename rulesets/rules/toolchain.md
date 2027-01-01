## toolchain

For every repository's toolchain and lint rules and every dependency you add or change, optimize for code that passes the checks the toolchain runs, on dependencies pinned the way the repository pins them.

The toolchain and lint-rule sections cover every language but shell.

### Toolchain

Checks are cheapest to pass from the first line. Before a job's first source file, extend what the repository has into the language's standard toolchain, with one version pin every tool reads, a strict type checker and a commit hook. `grant` gives way here: the toolchain comes with any job that writes source. Then write each line to pass it.

The commit hook runs every formatter, safe autofix and linter its toolchain offers on the staged files, restaging the fixes. Add any tool it skips, on the configuration as it stands.

Import through the module system, on the load paths the toolchain set. Give each module a name of its own, so it imports by name.

An inline suppression silences a check and leaves what it found, so restructure until the check passes without one.

### Dependencies

A common, maintained library has met cases a hand-rolled one has yet to meet. Where one does a job the code needs, install it and use it, even though the dependency list grows. A missing module gets installed too; a standard-library stand-in or a dropped task leaves the job undone. State the package and version in the message that installs it.

Declare every direct dependency in the range style the repository's declared dependencies share, and where they share none, at an exact version or a `~` patch range, `~` by default. Add a package bare, no version on the command line, then set the range the package manager wrote to that style. After an update, add or audit fix, do the same for every range it wrote on a direct dependency. Override floors on transitive packages follow the repository's version convention.

A pinned version may be bound to others. Before changing it, find what binds it, and move every package bound to it in the same change. A recorded reason is a lead until a run confirms the coupling.

### Lint rules

A lint rule's metadata, its fix classification and severity, says what a fix run changes, so read that before predicting. Where a lint rule conflicts with a compiler strictness flag, change the types or the interface until both pass on the config as it stands.
