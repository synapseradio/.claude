<!-- rule: comments -->
## comments

For every comment in source code you write or land an edit beside, a docstring, JSDoc, or TODO included, optimize for a comment written under the mandatory `comments` skill: before writing a comment, editing one, or landing an edit to code that has a comment beside it, load `comments` through the Skill tool once in this context, or read `~/.claude/skills/comments/SKILL.md` in full where the Skill tool is absent, and follow it in every comment you write and every edit you land beside one.

<!-- rule: worktrees -->
## worktrees

For every piece of work that changes files in a git repository and every request that lands while it runs and every git worktree you touch, optimize for work done under the mandatory `worktrees` skill: before the first edit, write, or commit in a git repository, a one-file change included, before splitting work into lanes or handing a lane to an agent, and before creating, landing, or removing a worktree, load `worktrees` through the Skill tool once in this context, or read `~/.claude/skills/worktrees/SKILL.md` in full where the Skill tool is absent, and follow it in every change, commit, and merge.

<!-- rule: writing-bash -->
## writing-bash

For every bash or shell file you write or change or review, optimize for work done under the mandatory `bash-style` skill: before writing, changing, or reviewing any shell file, however short the edit, a script, a sourced library, a git hook, a shell startup file, and the helpers and setup code of a bats suite included, and before writing a prompt that asks a delegate for any of these, load `bash-style` through the Skill tool once in this context, or read `~/.claude/skills/bash-style/SKILL.md` in full where the Skill tool is absent, and follow it in every line of shell you write.

<!-- rule: writing-bats -->
## writing-bats

For every bats test and every test of bash code you touch or run or judge, optimize for work done under the mandatory `bats-testing` skill: before writing, changing, running, or judging a bats file, a bats helper, or any other test of bash code, before reading what a bats run reports, and before writing a prompt that asks a delegate for any of these, load `bats-testing` through the Skill tool once in this context, or read `~/.claude/skills/bats-testing/SKILL.md` in full where the Skill tool is absent, and follow it in every case you write, run, or judge.
