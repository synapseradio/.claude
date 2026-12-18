#!/bin/bash
#
# Library for the warden hooks that judge a Bash command by what git says
# about the disk before the command runs. Source it after
# lib/command_words.sh; it defines functions and constants only. Uses only
# what /bin/bash 3.2 on macOS offers.
#
# Each hook supplies its own program match, its judge function, its deadline
# variable, and its denial wording. The library holds what both hooks share:
# the clean git environment, the envelope read, the scan for steps around the
# matched programs, and the deadline runner.
#
# Globals: GG_CWD, GG_COMMAND, GG_CD_SEEN, GG_AFTER_STEP, GG_DETAIL.

# The globals are this library's results; the hooks that source it read them.
# shellcheck disable=SC2034

# Words in the command text that change which repository or directory git
# reads. env and sudo can change directory.
readonly GG_WRAPPER_PATTERN='(^|[^[:alnum:]_.-])(env|sudo)([[:space:]]|$)'
readonly GG_CHDIR_OPTION_PATTERN='[[:space:]](-[A-Za-z]*[CD]|--chdir)([[:space:]=]|$)'

# What git_guard::read_envelope reports.
GG_CWD=''
GG_COMMAND=''

# What git_guard::scan_programs reports.
GG_CD_SEEN=0
GG_AFTER_STEP=0

# What git_guard::run_with_deadline reports.
GG_DETAIL=''

#######################################
# Drop the variables that locate a repository. A hook run from a linked
# worktree inherits them, and git would then judge the repository that holds
# the hook and not the one the command names.
#######################################
git_guard::unset_repository_env() {
  unset GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE GIT_PREFIX GIT_COMMON_DIR \
    GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_NAMESPACE \
    GIT_CEILING_DIRECTORIES
}

#######################################
# Read the PreToolUse envelope from stdin with one jq call.
# Globals:
#   GG_CWD, GG_COMMAND
# Outputs:
#   Nothing; GG_CWD holds the envelope's cwd, empty when it names none, and
#   GG_COMMAND the Bash command, newlines inside it kept.
#######################################
git_guard::read_envelope() {
  local fields
  # The cwd is the first line and the command the rest, so an empty cwd and a
  # multi-line command both survive.
  fields="$(jq -r '(.cwd // ""), (.tool_input.command // "")')"
  GG_CWD="${fields%%$'\n'*}"
  if [[ "${fields}" == *$'\n'* ]]; then
    GG_COMMAND="${fields#*$'\n'}"
  else
    GG_COMMAND=''
  fi
}

#######################################
# Say whether the command text holds a wrapper that can change directory
# together with an option that does.
# Arguments:
#   $1 - the command text.
# Returns:
#   0 when it does, 1 otherwise.
#######################################
git_guard::wrapper_may_chdir() {
  [[ "$1" =~ ${GG_WRAPPER_PATTERN} && "$1" =~ ${GG_CHDIR_OPTION_PATTERN} ]]
}

#######################################
# Walk the programs a command would run, in the order they run, and learn
# whether it changes directory and whether a program the hook matches follows
# another step. A shell run with -c is no step of its own; the programs in its
# script are.
# Globals:
#   GG_CD_SEEN, GG_AFTER_STEP
# Arguments:
#   $1 - the hook's match function. It takes a program line, returns 0 when
#        the line is a program the hook judges, and records the line itself.
#   $2 - 1 when a matched program is a step that a later match follows, 0
#        when it is not.
#   $3 - the command text.
#######################################
git_guard::scan_programs() {
  local match_fn="$1" matches_are_steps="$2" line
  local step_seen=0
  GG_CD_SEEN=0
  GG_AFTER_STEP=0

  while IFS= read -r line; do
    if "${match_fn}" "${line}"; then
      if ((step_seen)); then
        GG_AFTER_STEP=1
      fi
      if ((matches_are_steps)); then
        step_seen=1
      fi
      continue
    fi
    case "${line}" in
    cd | cd\ * | pushd | pushd\ * | popd | popd\ * | builtin\ *) GG_CD_SEEN=1 ;;
    esac
    if ! command_words::hands_script_to_shell "${line}"; then
      step_seen=1
    fi
  done < <(command_words::resolve "$3")
}

#######################################
# Run a function with a deadline. The function's stdout becomes GG_DETAIL; its
# stderr and stdin are closed. At the deadline the function's whole process
# group is killed, its children too.
#
# The wait is a read from a pipe, so a call starts no program of its own. The
# pipe carries records that end in a NUL: the job's PID and its verdict, in
# whichever order they land, then an empty one once the job is gone.
# Globals:
#   GG_DETAIL, TMPDIR
# Arguments:
#   $1 - seconds the function gets; a fraction rounds up, since bash 3.2 reads
#        with whole seconds only.
#   $2 - the function.
#   The rest - the function's arguments.
# Returns:
#   0 when the function succeeded in time, 1 when it failed or ran out of
#   time, 2 when the directory for scratch files cannot be written, where bash
#   3.2 cannot feed a here-string to the function.
#######################################
git_guard::run_with_deadline() {
  local seconds="$1" judge="$2" scratch="${TMPDIR:-/tmp}" record verdict
  shift 2
  GG_DETAIL=''

  [[ -d "${scratch}" && -w "${scratch}" && -x "${scratch}" ]] || return 2
  if [[ "${seconds}" =~ ^([0-9]*)\.[0-9]+$ ]]; then
    seconds=$((10#0${BASH_REMATCH[1]} + 1))
  fi

  {
    IFS= read -r -d '' record || true
    if [[ "${record}" != worker:* ]]; then
      verdict="${record}"
    elif ! IFS= read -r -d '' -t "${seconds}" verdict; then
      verdict='1:'
      kill -- "-${record#worker:}" 2>/dev/null || true
      IFS= read -r -d '' record || true
    fi
  } < <(
    exec 2>/dev/null
    # Monitor mode gives each background job its own process group, led by the
    # job's PID, so a negative PID in kill reaches the job's whole tree.
    set -m
    git_guard::report_verdict "${judge}" "$@" </dev/null &
    printf 'worker:%s\0' "$!"
    wait "$!" || true
    printf '\0'
  )

  GG_DETAIL="${verdict#*:}"
  [[ "${verdict%%:*}" == 0 ]]
}

#######################################
# Run a function and print its verdict as one record that ends in a NUL.
# Arguments:
#   $1 - the function.
#   The rest - the function's arguments.
# Outputs:
#   "<status>:<the function's stdout>" and a NUL, on stdout.
#######################################
git_guard::report_verdict() {
  local detail status=0
  detail="$("$@")" || status=$?
  printf '%s:%s\0' "${status}" "${detail}"
}
