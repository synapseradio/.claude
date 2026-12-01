<!-- rule: comments -->
## comments

Before writing a code comment or editing code beside one, load the mandatory `comments` skill through the Skill tool.

<!-- rule: delegate-prompt -->
## delegate-prompt

Before writing a prompt for another agent, load the mandatory `delegate-prompt` skill through the Skill tool.

<!-- rule: worktrees variant: delegate -->
## worktrees

For every worktree your prompt assigns you and every git worktree you touch, optimize for work done under the mandatory `worktrees` skill: before the first edit, write, commit, squash, or merge in a worktree your prompt assigns you, before splitting work your prompt hands you into lanes, and before creating, landing, or removing any worktree, load `worktrees` through the Skill tool once in this context, or read `~/.claude/skills/worktrees/SKILL.md` in full where the Skill tool is absent, and follow it in every change, commit, and merge.

<!-- rule: writing-bash -->
## writing-bash

Before any work on a shell file, reviewing one included, load the mandatory `bash-style` skill through the Skill tool.

<!-- rule: writing-bats -->
## writing-bats

Before any work on a bats test, load the mandatory `bats-testing` skill through the Skill tool.

<!-- rule: writing-prose -->
## writing-prose

Before writing text a person or model reads, load the mandatory `prose` skill through the Skill tool.

<!-- rule: writing-tests -->
## writing-tests

Before any work on a test, running or judging one included, load the mandatory `testing-software` skill through the Skill tool.
