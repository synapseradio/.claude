#!/bin/bash
#
# PreToolUse hook for the Bash, Write, Edit, and MultiEdit tools.
#
# Refuses (permissionDecision: "deny") a call that starts a Claude session
# with permission checks bypassed, and a call that writes a file which would
# start one later. A session started that way acts outside the approvals the
# person gave.
#
# A bypass token is the flag that skips every permission check, its allow
# variant, or the bypass mode given to a permission-mode setting: the
# --permission-mode option, or a permission_mode, permissionMode, or
# defaultMode key.
#
# A launch shape is text that starts a Claude session. The word claude counts
# only where a program name stands or a string literal holds it:
#   - at the start of a line, after any VAR=value assignments and a prefix
#     such as exec, nohup, env, command, or time;
#   - right after one of ; && || | $( (, under the same prefixes;
#   - right after a quote mark, as in ["claude", "-p"] or spawn('claude').
# A path ending in /claude counts in each of those places. A backtick is not
# a launch position, so claude inside inline markdown code, or in the middle
# of a sentence, is no launch shape. The npm package that ships it and the
# Agent SDK in Python or TypeScript, including its query call, count wherever
# they appear.
#
# Bash is refused when a program the command would run is claude and its
# arguments hold a bypass token, `--settings` JSON included. It is refused
# when a program is a python, node, bun, deno, ruby, or perl interpreter, run
# directly, by path, behind a wrapper such as env, or behind uv run, and the
# text after its inline-code flag (-c, -e, -E, --eval, -p, --print) holds a
# launch shape and a bypass token. The code a shell runs with -c is read as
# the programs command_words::resolve lists in it. It is also refused when the
# command writes a file (a redirect, tee, or a here-document) and its text
# holds a launch shape and a bypass token.
#
# Write, Edit, and MultiEdit are refused when the new text holds a launch
# shape and a bypass token, and when the path's name matches settings*.json
# and the new text holds the bypass mode, so an Edit that swaps only the mode
# value is caught.
#
# Silent: a search for the words, claude with no bypass token or with another
# permission mode, text that names a token with no launch shape, and prose
# that mentions claude beside a token, and inline interpreter code that holds
# a token or a launch shape alone.
#
# Globals: none exported.
# Stdin:   PreToolUse hook JSON envelope.
# Stdout:  hookSpecificOutput JSON when denying; nothing when allowing.
# Exit:    0 in all cases (the decision travels on stdout, not the exit code).
# Sourced: defines decide_bash, decide_file, and main, and runs none.

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
# shellcheck source=lib/command_words.sh
source "${SCRIPT_DIR}/lib/command_words.sh"
# shellcheck source=lib/decision.sh
source "${SCRIPT_DIR}/lib/decision.sh"

# The token words are joined from parts, so that this file holds no complete
# token and the guard does not refuse edits to itself.
readonly FLAG_WORD='dangerously-''skip-permissions'
readonly MODE_VALUE='bypass''Permissions'
readonly TOKEN_PATTERN="(--(allow-)?)?${FLAG_WORD}|(permission-mode|permissionMode|permission_mode|defaultMode)[^[:alnum:]]{1,8}${MODE_VALUE}"
# The pieces of LAUNCH_PATTERN. A program word is claude or a path ending in
# /claude, followed by a character that does not extend the name. A command
# start is where a program word may stand: the start of the text or of a line,
# or right after an operator, past any assignments and prefix words. A quote
# mark directly before the word opens a string literal that holds it.
readonly CLAUDE_WORD='([^[:space:]"'"'"']*/)?claude($|[^[:alnum:]_./-])'
readonly PREFIX_WORD='([A-Za-z_][A-Za-z0-9_]*=[^[:space:]]*|exec|nohup|env|command|time|sudo|nice)'
readonly COMMAND_START='(^|'$'\n''|;|&&|\|\|?|\$\(|\()[[:space:]]*('"${PREFIX_WORD}"'[[:space:]]+)*'
readonly SDK_NAMES='anthropic-ai/claude-code|claude_agent_sdk|claude-agent-sdk|ClaudeSDKClient|query\('
readonly LAUNCH_PATTERN="${COMMAND_START}${CLAUDE_WORD}|[\"']${CLAUDE_WORD}|${SDK_NAMES}"
# The interpreters whose inline-code flag the guard reads.
readonly INTERPRETER_PATTERN='^(python([0-9]+(\.[0-9]+)*)?|node|nodejs|bun|deno|ruby|perl)$'
# The uv run options that take their value from the next word.
readonly UV_VALUE_OPTIONS=' --with --with-editable --with-requirements --python -p --project --directory --env-file --extra --group --package --index --default-index '
# A redirect that discards output or duplicates a descriptor writes no file.
readonly DISCARD_PATTERN='[0-9&]*>>?&?(/dev/null|[0-9]+|-)'
readonly TEE_PATTERN='(^|[^[:alnum:]_.-])tee($|[^[:alnum:]_.-])'

# The token the last call to refused_token found.
REFUSED_TOKEN=''

# The code the last successful call to inline_code found.
INLINE_CODE=''

#######################################
# Say whether a text holds a bypass token, and record the first one found.
# Globals:
#   REFUSED_TOKEN, TOKEN_PATTERN, CW_SPACE
# Arguments:
#   $1 - the text.
# Returns:
#   0 when the text holds one, 1 otherwise.
#######################################
refused_token() {
  [[ "$1" =~ ${TOKEN_PATTERN} ]] || return 1
  REFUSED_TOKEN="${BASH_REMATCH[0]//${CW_SPACE}/ }"
}

#######################################
# Say whether a text holds a launch shape.
# Globals:
#   LAUNCH_PATTERN
# Arguments:
#   $1 - the text.
#######################################
holds_launch_shape() {
  [[ "$1" =~ ${LAUNCH_PATTERN} ]]
}

#######################################
# Say whether a command writes a file: a redirect to a path, tee, or a
# here-document. A redirect to /dev/null or to a descriptor does not count.
# Globals:
#   DISCARD_PATTERN, TEE_PATTERN
# Arguments:
#   $1 - the command text.
#######################################
writes_a_file() {
  local rest="$1" found
  while [[ "${rest}" =~ ${DISCARD_PATTERN} ]]; do
    found="${BASH_REMATCH[0]}"
    rest="${rest%%"${found}"*}${rest#*"${found}"}"
  done
  [[ "${rest}" == *'>'* || "${rest}" == *'<<'* || "${rest}" =~ ${TEE_PATTERN} ]]
}

#######################################
# Say whether a program line, as command_words::resolve prints it, starts a
# Claude session.
# Arguments:
#   $1 - the program line.
#######################################
starts_claude() {
  local name="${1%% *}"
  [[ "${name}" == claude || "${name}" == */claude ||
    "$1" == *'@anthropic-ai/claude-code'* ]]
}

#######################################
# Say whether a word is the flag that hands inline code to an interpreter.
# Arguments:
#   $1 - the interpreter's name.
#   $2 - the word.
#######################################
is_inline_code_flag() {
  case "$1" in
  python*) [[ "$2" =~ ^-[A-Za-z]*c$ ]] ;;
  node | nodejs) [[ "$2" == -e || "$2" == -p || "$2" == -pe ||
    "$2" == --eval || "$2" == --print ]] ;;
  bun | deno) [[ "$2" == -e || "$2" == --eval ]] ;;
  ruby) [[ "$2" == -e ]] ;;
  perl) [[ "$2" == -e || "$2" == -E ]] ;;
  *) return 1 ;;
  esac
}

#######################################
# Find the inline code a program line hands to an interpreter, as
# command_words::resolve prints the line. The interpreter is the first word,
# or the first word after `uv run` and its options. The code is the text after
# the inline-code flag, arguments included, since an interpreter passes those
# to the code it runs.
# Globals:
#   INLINE_CODE, CW_SPACE, CW_NEWLINE, INTERPRETER_PATTERN, UV_VALUE_OPTIONS
# Arguments:
#   $1 - the program line.
# Returns:
#   0 when the line holds inline code, with it in INLINE_CODE; 1 otherwise.
#######################################
inline_code() {
  local -a words
  local count index=0 name position
  IFS=' ' read -r -a words <<<"$1"
  count="${#words[@]}"
  if [[ "${words[0]##*/}" == uv && "${words[1]-}" == run ]]; then
    index=2
    while ((index < count)) && [[ "${words[index]}" == -* ]]; do
      if [[ "${words[index]}" == -- ]]; then
        index=$((index + 1))
        break
      fi
      if [[ "${UV_VALUE_OPTIONS}" == *" ${words[index]} "* ]]; then
        index=$((index + 2))
      else
        index=$((index + 1))
      fi
    done
  fi
  ((index < count)) || return 1
  name="${words[index]##*/}"
  [[ "${name}" =~ ${INTERPRETER_PATTERN} ]] || return 1
  for ((position = index + 1; position < count; position++)); do
    if is_inline_code_flag "${name}" "${words[position]}"; then
      INLINE_CODE="${words[*]:position+1}"
    elif [[ "${words[position]}" == --eval=* && "${name}" =~ ^(node|nodejs|bun|deno)$ ]]; then
      INLINE_CODE="${words[position]#--eval=} ${words[*]:position+1}"
    else
      continue
    fi
    INLINE_CODE="${INLINE_CODE//${CW_SPACE}/ }"
    INLINE_CODE="${INLINE_CODE//${CW_NEWLINE}/$'\n'}"
    return 0
  done
  return 1
}

#######################################
# Compose the reason for a refused call.
# Arguments:
#   $1 - the refused token.
#   $2 - what the call would do.
# Outputs:
#   The reason on stdout.
#######################################
refusal_reason() {
  printf '%s\n' "$2 with permissions bypassed (${1}) is refused: that session would act outside the approvals you gave. Scope what it may do instead: pass --allowedTools with the tools it needs, or list them in the project's settings allow list. Or run a session the user can answer."
}

#######################################
# Decide on a command the Bash tool proposes.
# Globals:
#   GUARD_DECISION, GUARD_REASON, REFUSED_TOKEN
# Arguments:
#   $1 - the command.
#######################################
decide_bash() {
  local command="$1" line
  decision::clear

  if [[ "${command}" != *"${FLAG_WORD}"* && "${command}" != *"${MODE_VALUE}"* ]]; then
    return 0
  fi

  while IFS= read -r line; do
    if starts_claude "${line}" && refused_token "${line}"; then
      decision::reach deny "$(refusal_reason "${REFUSED_TOKEN}" 'Starting a Claude session')"
      return 0
    fi
    if inline_code "${line}" && refused_token "${INLINE_CODE}" &&
      holds_launch_shape "${INLINE_CODE}"; then
      decision::reach deny "$(refusal_reason "${REFUSED_TOKEN}" 'Running inline code that starts a Claude session')"
      return 0
    fi
  done < <(command_words::resolve "${command}")

  if refused_token "${command}" && holds_launch_shape "${command}" &&
    writes_a_file "${command}"; then
    decision::reach deny "$(refusal_reason "${REFUSED_TOKEN}" 'Writing a file that starts a Claude session')"
  fi
}

#######################################
# Decide on a file the Write, Edit, or MultiEdit tool proposes.
# Globals:
#   GUARD_DECISION, GUARD_REASON, REFUSED_TOKEN
# Arguments:
#   $1 - the file path.
#   $2 - the new text: the content, or each new_string joined by newlines.
#######################################
decide_file() {
  local path="$1" text="$2"
  decision::clear

  if [[ "${text}" != *"${FLAG_WORD}"* && "${text}" != *"${MODE_VALUE}"* ]]; then
    return 0
  fi

  if [[ "${path##*/}" == settings*.json && "${text}" == *"${MODE_VALUE}"* ]]; then
    decision::reach deny "$(refusal_reason "${MODE_VALUE}" 'Setting a settings file to run sessions')"
    return 0
  fi

  if refused_token "${text}" && holds_launch_shape "${text}"; then
    decision::reach deny "$(refusal_reason "${REFUSED_TOKEN}" 'Writing a file that starts a Claude session')"
  fi
}

main() {
  local envelope tool command path text
  envelope="$(cat)"
  tool="$(jq -r '.tool_name // ""' <<<"${envelope}")"
  case "${tool}" in
  Write | Edit | MultiEdit)
    path="$(jq -r '.tool_input.file_path // ""' <<<"${envelope}")"
    text="$(jq -r '[.tool_input.content, .tool_input.new_string,
        ((.tool_input.edits // [])[].new_string)]
        | map(select(. != null)) | join("\n")' <<<"${envelope}")"
    decide_file "${path}" "${text}"
    ;;
  *)
    command="$(jq -r '.tool_input.command // ""' <<<"${envelope}")"
    decide_bash "${command}"
    ;;
  esac
  decision::print
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
