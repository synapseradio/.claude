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
#   - curl anchored to command position, optionally behind one bare wrapper
#     word (nohup, time, sudo, and the like), so the name inside a quoted
#     argument does not trigger a denial
#   - a body flag (-d, --data*, --json), an upload flag (-T, --upload-file),
#     a form flag (-F, --form*), or a mutating method (-X POST and kin)
#   - every http and https target must parse as loopback to stay silent, so a
#     command carrying no recognizable target is denied
#
# Globals: none.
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

readonly CURL_AT_COMMAND_POSITION='(^|[|;&(`]|\$\()[[:space:]]*([A-Za-z0-9_.-]+[[:space:]]+)?curl[[:space:]]'

readonly DATA_SEND_FLAG='(^|[[:space:]])(-[a-zA-Z]*[dFT][a-zA-Z]*([[:space:]]|=|$)|--(data[a-z-]*|json|form[a-z-]*|upload-file)([[:space:]]|=|$)|(-X|--request)[[:space:]]*(POST|PUT|PATCH|DELETE))'

readonly URL_TOKEN='https?://[^[:space:]"'\''`]+'

readonly NO_URL_REASON='This curl would send a request body or a file to a host outside loopback, which can carry local data off the machine. No URL shows in the command, so the host it reaches cannot be checked. Write the URL into the command, aimed at localhost to test against your own machine. To send data to another host, tell the user what the body or file holds and where it goes, and ask them to run the command in their own terminal.'

#######################################
# Print the host of a URL as written: the text between the scheme and the
# first slash, without any userinfo. A port, a query or a fragment before the
# first slash stays in it.
# Arguments:
#   $1 - a URL carrying an http or https scheme.
# Outputs:
#   The host on stdout.
#######################################
url_host() {
  local host="${1#*://}"
  host="${host%%/*}"
  printf '%s\n' "${host##*@}"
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
  host="$(url_host "${1%%[?#]*}")"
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
  local host
  host="$(url_host "$1")"

  [[ "${host}" =~ ^(localhost|127(\.[0-9]{1,3}){3}|0\.0\.0\.0|\[::1\]|[a-zA-Z0-9-]+\.localhost)(:[0-9]+)?$ ]]
}

#######################################
# Decide on a command the Bash tool proposes.
# Globals:
#   GUARD_DECISION, GUARD_REASON
# Arguments:
#   $1 - the command.
#######################################
decide_bash() {
  local command="$1" token url
  local -a urls=()
  decision::clear

  if [[ -z "${command}" ]]; then
    return 0
  fi

  if ! grep -Eq "${CURL_AT_COMMAND_POSITION}" <<<" ${command}"; then
    return 0
  fi

  if ! grep -Eq "${DATA_SEND_FLAG}" <<<"${command}"; then
    return 0
  fi

  # A read loop rather than mapfile, which /bin/bash 3.2 on macOS lacks.
  while IFS= read -r token; do
    urls+=("${token}")
  done < <(grep -oE "${URL_TOKEN}" <<<"${command}" || true)

  if ((${#urls[@]} == 0)); then
    decision::reach deny "${NO_URL_REASON}"
    return 0
  fi

  for url in "${urls[@]}"; do
    if ! is_loopback "${url}"; then
      decision::reach deny "$(name_host_in_reason "${url}")"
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
