#!/bin/bash
#
# Library for the warden guards: the decision a guard reaches about one tool
# call, and the JSON that carries it to the harness. Source it; it defines
# functions and the globals below only. Uses only what /bin/bash 3.2 on macOS
# offers.
#
# A guard's decision function fills the globals and prints nothing; its main
# reads the envelope, calls that function, and prints through
# decision::print, so a test can call the decision function in its own shell.
#
# Globals: GUARD_DECISION, GUARD_REASON, GUARD_WARNING.

# The globals are this library's results; the guards that source it set them.
# shellcheck disable=SC2034

# The decision on the last tool call judged: "deny", or empty where the guard
# has nothing to say, and the reason shown with it. A guard denies or stays
# silent; no decision asks the person.
GUARD_DECISION=''
GUARD_REASON=''

# A warning for a call the guard lets run: text for the agent and the user,
# empty where there is none. A denial outranks it.
GUARD_WARNING=''

#######################################
# Forget the last decision, ahead of judging a new tool call.
# Globals:
#   GUARD_DECISION, GUARD_REASON
#######################################
decision::clear() {
  GUARD_DECISION=''
  GUARD_REASON=''
  GUARD_WARNING=''
}

#######################################
# Record a denial.
# Globals:
#   GUARD_DECISION, GUARD_REASON
# Arguments:
#   $1 - "deny", the only decision a guard reaches.
#   $2 - the reason shown with it.
# Returns:
#   1, with nothing recorded, when $1 is anything but "deny".
#######################################
decision::reach() {
  if [[ "$1" != deny ]]; then
    printf 'decision::reach: "deny" is the only decision, got "%s"\n' "$1" >&2
    return 1
  fi
  GUARD_DECISION="$1"
  GUARD_REASON="$2"
}

#######################################
# Record a warning: the call runs, and the agent and the user are told why to
# take care. The first warning of a call stays.
# Globals:
#   GUARD_WARNING
# Arguments:
#   $1 - the warning text.
#######################################
decision::warn() {
  [[ -n "${GUARD_WARNING}" ]] || GUARD_WARNING="$1"
}

#######################################
# Print the recorded decision as the PreToolUse hook output, or nothing when
# there is none. A denial prints as the permission decision. A warning prints
# with no permission decision, as context for the agent and a message for the
# user, and the call goes ahead.
# Globals:
#   GUARD_DECISION, GUARD_REASON, GUARD_WARNING
# Outputs:
#   The hook output JSON on stdout.
#######################################
decision::print() {
  if [[ -z "${GUARD_DECISION}" ]]; then
    [[ -n "${GUARD_WARNING}" ]] || return 0
    jq -nc --arg w "${GUARD_WARNING}" \
      '{systemMessage:$w,hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:$w}}'
    return 0
  fi
  jq -nc --arg d "${GUARD_DECISION}" --arg r "${GUARD_REASON}" \
    '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:$d,permissionDecisionReason:$r}}'
}

#######################################
# Say whether a denial is recorded.
# Globals:
#   GUARD_DECISION
# Returns:
#   0 when one is, 1 otherwise.
#######################################
decision::reached() {
  [[ -n "${GUARD_DECISION}" ]]
}

#######################################
# Read a Bash tool envelope on stdin, judge its command and the session's
# working directory with the guard's decide_bash, and print the decision. The body of a Bash guard's main.
# Globals:
#   GUARD_DECISION, GUARD_REASON
# Outputs:
#   The permission decision JSON on stdout, or nothing.
#######################################
decision::main_bash() {
  local envelope command cwd
  envelope="$(cat)"
  command="$(jq -r '.tool_input.command // ""' <<<"${envelope}")"
  cwd="$(jq -r '.cwd // ""' <<<"${envelope}")"
  decide_bash "${command}" "${cwd}"
  decision::print
}
