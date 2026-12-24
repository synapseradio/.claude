#!/bin/bash
#
# PreToolUse hook for the Bash tool.
#
# Reads the hook input JSON from stdin, extracts the proposed shell command,
# and denies a curl that would send a request body or a file to a host outside
# loopback. A read-only fetch stays silent, so reading documentation over the
# network goes through.
#
# Coverage is conservative, and doubt resolves toward denying:
#   - the command line splits into simple commands at an unquoted ; | & or
#     newline and at the edges of $( ), ( ) and backticks, so a flag or URL
#     of another program on the line never counts toward a curl
#   - a simple command counts as curl when curl opens it, optionally behind
#     one bare wrapper word (nohup, time, sudo, and the like), so the name
#     inside a quoted argument does not trigger a denial
#   - a body flag (-d, --data*, --json), an upload flag (-T, --upload-file),
#     a form flag (-F, --form*), or a mutating method (-X POST and kin) in
#     that simple command
#   - every http and https target of that simple command must parse as
#     loopback to stay silent, so one carrying no recognizable target is
#     denied. A port written as a shell variable still counts as loopback;
#     a variable anywhere in the host name does not.
#
# Globals: SIMPLE_COMMANDS, set by split_simple_commands; URL_HOST, set by
#          url_host.
# Stdin:   PreToolUse hook JSON envelope.
# Stdout:  hookSpecificOutput JSON when denying; nothing when staying silent.
# Exit:    0 in all cases (the decision travels on stdout, not the exit code).
# Sourced: defines decide_bash and main, and runs neither.

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
# shellcheck source=lib/decision.sh
source "${SCRIPT_DIR}/lib/decision.sh"

readonly BACKSLASH=$'\\'

# A sed program that starts a new line at each character of shell syntax.
readonly BREAK_AT_SYNTAX=$'s/[\'"`();|&\\]/\\\n&/g'

readonly CURL_OPENS_COMMAND='^[[:space:]]*([A-Za-z0-9_.-]+[[:space:]]+)?curl[[:space:]]'

readonly LOOPBACK_HOST='^(localhost|127(\.[0-9]{1,3}){3}|0\.0\.0\.0|\[::1\]|[a-zA-Z0-9-]+\.localhost)(:([0-9]+|\$[A-Za-z_][A-Za-z0-9_]*|\$\{[A-Za-z_][A-Za-z0-9_]*\}))?$'

readonly DATA_SEND_FLAG='(^|[[:space:]])(-[a-zA-Z]*[dFT][a-zA-Z]*([[:space:]]|=|$)|--(data[a-z-]*|json|form[a-z-]*|upload-file)([[:space:]]|=|$)|(-X|--request)[[:space:]]*(POST|PUT|PATCH|DELETE))'

readonly URL_TOKEN='https?://[^[:space:]"'\''`]+'

# The characters that end a URL, as word separators for read.
readonly URL_BOUNDARY=$' \t\v\f\r"\'`'

readonly NO_URL_REASON='This curl would send a request body or a file to a host outside loopback, which can carry local data off the machine. No URL shows in the command, so the host it reaches cannot be checked. Write the URL into the command, aimed at localhost to test against your own machine. To send data to another host, tell the user what the body or file holds and where it goes, and ask them to run the command in their own terminal.'

#######################################
# Set URL_HOST to the host of a URL as written: the text between the scheme
# and the first slash, without any userinfo. A port, a query or a fragment
# before the first slash stays in it.
# Globals:
#   URL_HOST
# Arguments:
#   $1 - a URL carrying an http or https scheme.
#######################################
url_host() {
  URL_HOST="${1#*://}"
  URL_HOST="${URL_HOST%%/*}"
  URL_HOST="${URL_HOST##*@}"
}

#######################################
# Compose the reason for a curl that sends data to a host outside loopback,
# naming the host. Only the host is quoted: a URL can carry a credential in
# its userinfo or query, so the URL is cut at its query or fragment before
# the host is read.
# Arguments:
#   $1 - a URL carrying an http or https scheme.
# Outputs:
#   The reason on stdout.
#######################################
name_host_in_reason() {
  local host
  url_host "${1%%[?#]*}"
  host="${URL_HOST}"
  printf '%s\n' "This curl would send a request body or a file to ${host}, a host outside loopback, which can carry local data off the machine. To test against your own machine, point it at localhost. To send data to ${host}, tell the user what the body or file holds, and ask them to run the command in their own terminal."
}

#######################################
# Report whether a URL addresses the loopback interface. A query or fragment
# written straight after the host is part of the host, so it does not read
# as loopback.
# Arguments:
#   $1 - a URL carrying an http or https scheme.
# Returns:
#   0 when the host is loopback, 1 otherwise.
#######################################
is_loopback() {
  url_host "$1"
  [[ "${URL_HOST}" =~ ${LOOPBACK_HOST} ]]
}

#######################################
# Report whether any one line of a simple command carries a flag that sends
# data.
# Arguments:
#   $1 - one simple command.
# Returns:
#   0 when a line does, 1 otherwise.
#######################################
sends_data() {
  local line
  while IFS= read -r line; do
    if [[ "${line}" =~ ${DATA_SEND_FLAG} ]]; then
      return 0
    fi
  done <<<"$1"
  return 1
}

#######################################
# Split a command line into its simple commands, quote-aware. A simple command
# ends at an unquoted ; | & or newline. The text inside $( ), ( ) or backticks
# becomes simple commands of its own, and the enclosing simple command carries
# the placeholder X where that text stood, so arguments written after it stay
# with their command. Single quotes hide everything; double quotes hide all
# but $( ) and backticks; a backslash hides the next character.
# Arguments:
#   $1 - the command line.
# Globals:
#   SIMPLE_COMMANDS - set to the simple commands, in order of their end.
#######################################
split_simple_commands() {
  local tokens token syntax='' text piece='' top
  local in_single=0 escaped=0 after_dollar=0 first=1
  local -a kinds=() outer=()
  SIMPLE_COMMANDS=()
  tokens="$(printf '%s\n' "$1" | LC_ALL=C sed "${BREAK_AT_SYNTAX}")"

  # The loop appends to its arrays by index: in bash 3.2 the cost of
  # array+=( ) grows with the array.
  while IFS= read -r token; do
    case "${token}" in
    [\'\"\`\(\)\;\|\&\\]*)
      syntax="${token:0:1}"
      text="${token:1}"
      ;;
    *)
      # A line that opens on no syntax starts where the command has a newline.
      syntax=$'\n'
      text="${token}"
      ;;
    esac
    if ((first)); then
      first=0
      [[ "${syntax}" != $'\n' ]] || syntax=''
    fi
    top=''
    if ((${#kinds[@]} > 0)); then
      top="${kinds[${#kinds[@]} - 1]}"
    fi

    if ((escaped)); then
      escaped=0
      piece+="${syntax}"
    elif ((in_single)); then
      piece+="${syntax}"
      if [[ "${syntax}" == "'" ]]; then
        in_single=0
      fi
    elif [[ "${syntax}" == "${BACKSLASH}" ]]; then
      piece+="${syntax}"
      if [[ -z "${text}" ]]; then
        escaped=1
      elif [[ "${text}" == '$' ]]; then
        piece+="${text}"
        text=''
      fi
    elif [[ "${syntax}" == '`' ]]; then
      if [[ "${top}" == '`' ]]; then
        SIMPLE_COMMANDS[${#SIMPLE_COMMANDS[@]}]="${piece}"
        piece="${outer[${#outer[@]} - 1]}X"
        unset "kinds[${#kinds[@]} - 1]" "outer[${#outer[@]} - 1]"
      else
        kinds[${#kinds[@]}]='`'
        outer[${#outer[@]}]="${piece}"
        piece=''
      fi
    elif [[ "${top}" == '"' ]]; then
      if [[ "${syntax}" == '"' ]]; then
        unset "kinds[${#kinds[@]} - 1]" "outer[${#outer[@]} - 1]"
        piece+="${syntax}"
      elif [[ "${syntax}" == '(' ]] && ((after_dollar)); then
        kinds[${#kinds[@]}]='('
        outer[${#outer[@]}]="${piece}"
        piece=''
      else
        piece+="${syntax}"
      fi
    else
      case "${syntax}" in
      "'")
        in_single=1
        piece+="${syntax}"
        ;;
      '"')
        kinds[${#kinds[@]}]='"'
        outer[${#outer[@]}]=''
        piece+="${syntax}"
        ;;
      '(')
        kinds[${#kinds[@]}]='('
        outer[${#outer[@]}]="${piece}"
        piece=''
        ;;
      ')')
        SIMPLE_COMMANDS[${#SIMPLE_COMMANDS[@]}]="${piece}"
        piece=''
        if [[ "${top}" == '(' ]]; then
          piece="${outer[${#outer[@]} - 1]}X"
          unset "kinds[${#kinds[@]} - 1]" "outer[${#outer[@]} - 1]"
        fi
        ;;
      ';' | '|' | '&' | $'\n')
        SIMPLE_COMMANDS[${#SIMPLE_COMMANDS[@]}]="${piece}"
        piece=''
        ;;
      *) ;;
      esac
    fi

    piece+="${text}"
    after_dollar=0
    if [[ "${text}" == *'$' ]]; then
      after_dollar=1
    fi
  done <<<"${tokens}"
  SIMPLE_COMMANDS[${#SIMPLE_COMMANDS[@]}]="${piece}"
}

#######################################
# Decide on one simple command: deny a curl that sends data to a host outside
# loopback.
# Globals:
#   GUARD_DECISION, GUARD_REASON
# Arguments:
#   $1 - one simple command.
# Returns:
#   0 when it reached a denial, 1 otherwise.
#######################################
decide_simple_command() {
  local simple="$1" word url found=0
  local -a words

  if [[ "${simple}" != *curl* || ! "${simple}" =~ ${CURL_OPENS_COMMAND} ]]; then
    return 1
  fi

  if ! sends_data "${simple}"; then
    return 1
  fi

  while IFS="${URL_BOUNDARY}" read -r -a words; do
    for word in ${words[@]+"${words[@]}"}; do
      while [[ "${word}" == *http* && "${word}" =~ ${URL_TOKEN} ]]; do
        url="${BASH_REMATCH[0]}"
        found=1
        if ! is_loopback "${url}"; then
          decision::reach deny "$(name_host_in_reason "${url}")"
          return 0
        fi
        word="${word#*"${url}"}"
      done
    done
  done <<<"${simple}"

  if ((! found)); then
    decision::reach deny "${NO_URL_REASON}"
    return 0
  fi
  return 1
}

#######################################
# Decide on a command the Bash tool proposes.
# Globals:
#   GUARD_DECISION, GUARD_REASON
# Arguments:
#   $1 - the command.
#######################################
decide_bash() {
  local command="$1" simple
  decision::clear

  if [[ "${command}" != *curl* ]]; then
    return 0
  fi

  split_simple_commands "${command}"

  # bash copies the caller's positional parameters on every function call, so
  # the loop below runs without the command among them.
  set --
  for simple in "${SIMPLE_COMMANDS[@]}"; do
    if decide_simple_command "${simple}"; then
      return 0
    fi
  done
}

main() {
  decision::main_bash
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
