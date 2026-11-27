#!/bin/bash
#
# PreToolUse hook for the Bash tool: judge each sleep by its duration.
#
# A sleep holds the turn and the wall clock on a guess at how long something
# takes. A command run with run_in_background resumes the session when it
# exits, at no cost while it runs.
#
#   Warn: every sleep in the command waits 60 seconds or less in total, as a
#   literal the guard reads: a number with an optional decimal part and an
#   optional suffix s, m, h, or d, and several operands, which sleep sums
#   (lib/sleep_duration.sh). The command runs, and the agent and the user get
#   the sleep line and the cheaper route.
#
#   Deny: any one sleep in the command waits more than 60 seconds, waits
#   forever, takes a variable or a command substitution, takes no operand, or
#   takes one the guard cannot read.
#
# Each sleep is judged by its own duration alone, so a short sleep in a loop
# body warns like any other. A command holding several sleeps is denied when
# any one denies, and warned otherwise.
#
# sleep counts when it is a program the command runs, as the splitting in
# lib/command_words.sh defines it: at the start of the command or of any
# part after &&, ||, ;, |, &, a newline, or a subshell or $( opener, behind
# a wrapper such as nohup or env, named by path, and inside a `sh -c`
# string. The word sleep inside a quoted argument, a regex, a path, or a
# longer name names no program and stays allowed.
#
# Sourced: defines decide_bash and main, and runs neither.

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
# shellcheck source=lib/command_words.sh
source "${SCRIPT_DIR}/lib/command_words.sh"
# shellcheck source=lib/decision.sh
source "${SCRIPT_DIR}/lib/decision.sh"
# shellcheck source=lib/sleep_duration.sh
source "${SCRIPT_DIR}/lib/sleep_duration.sh"

# What follows the quoted sleep command in the reason.
readonly DENIAL_STEM=' holds the session on a guess at how long something takes. Run the command in the background with run_in_background set on the Bash call, do the work that does not depend on it, and end the turn: the harness resumes the session with a completion notice when the command exits. To read a log or a result, run a command that exits, once. To wait on something outside the session, such as a CI run, run the command that blocks on it, such as gh run watch, in the background the same way.'

# What follows the quoted sleep command in the warning.
readonly WARNING_STEM=' is short, so the command runs, but it still holds the session on a guess at how long something takes. Run the command in the background with run_in_background set on the Bash call and end the turn: the harness resumes the session with a completion notice when it exits, at no cost while it runs.'

#######################################
# Decide on a command the Bash tool proposes: deny it when any sleep in it
# waits past the limit or cannot be read, warn when it holds sleeps and every
# one is short, and say nothing when it holds none.
# Globals:
#   GUARD_DECISION, GUARD_REASON, GUARD_WARNING
# Arguments:
#   $1 - the command.
#######################################
decide_bash() {
  local command="$1" candidate first='' long=''
  local substitution="\$(...)"
  decision::clear

  if [[ -z "${command}" ]]; then
    return 0
  fi

  while IFS= read -r candidate; do
    candidate="${candidate//${CW_SUBST}/${substitution}}"
    [[ "${candidate}" == sleep || "${candidate}" == sleep\ * ]] || continue
    first="${first:-${candidate}}"
    if ! sleep_duration::within_limit "${candidate}"; then
      long="${candidate}"
      break
    fi
  done < <(command_words::resolve_marked "${command}")

  [[ -n "${first}" ]] || return 0

  # The quoting helper is needed on a denial or a warning only.
  # shellcheck source=lib/reason_text.sh
  source "${SCRIPT_DIR}/lib/reason_text.sh"
  if [[ -n "${long}" ]]; then
    decision::reach deny "$(reason_text::quote "${long}" 40)${DENIAL_STEM}"
  else
    decision::warn "$(reason_text::quote "${first}" 40)${WARNING_STEM}"
  fi
}

main() {
  decision::main_bash
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
