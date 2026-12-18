#!/bin/bash
#
# PreToolUse hook for the Bash and Read tools.
#
# Reads the hook input JSON from stdin and refuses (permissionDecision:
# "deny") when the proposed call would read a file at a secret-shaped
# path. For Bash it inspects the shell command; for Read it inspects the
# target path. Both branches test the same pattern set, so the policy has
# one definition.
#
# A deny rule on the Read tool does not cover this, because the Bash tool
# opens a file without going through Read. This guard closes that route.
#
# Coverage is conservative, and every pattern below holds on any machine:
#   - SSH/AWS/GnuPG/kube directory paths, whether written under $HOME, ~,
#     or an absolute home directory on either macOS or Linux
#   - SSH private key filenames (id_rsa, id_ed25519, id_ecdsa, id_dsa)
#   - .env, .env.local, .env.<name>.local
#   - a private/ directory inside a dotfiles checkout, the usual home of
#     shell functions that export keys
#   - a file named to be sourced for its secrets: secrets.env, secrets.sh
#     and its shell variants, anything.secrets, and a .secrets directory
#
# Two shapes stay out of the set that ships, and neither is forbidden. A
# user turns either on in the banned-reads file described below.
#   - a bare "credentials" or "secrets" substring, which appears in too
#     many ordinary paths to deny for everyone
#   - a bare private/ segment, which would deny /private/tmp and
#     /private/var, the real /tmp and /var on macOS. The dotfiles
#     component is what makes the shipped pattern safe to hold.
#
# One shape no pattern here reaches: the file an apiKeyHelper reads. That
# file answers to no naming convention, and any pattern wide enough to find
# it by name also denies ~/.ssh/known_hosts, a keyboard layout, or a
# keychain export. Where such a helper sits in a dotfiles private/ store or
# carries a secrets name, the patterns above catch it. Otherwise a user
# names it in the banned-reads file, and the README says so plainly.
#
# Nothing here names a directory particular to one person's machine.
#
# Globals: MODE, SUBJECT (set by decide_bash and decide_read before the
#          checks run).
# Stdin:   PreToolUse hook JSON envelope.
# Stdout:  hookSpecificOutput JSON when denying; nothing when allowing.
# Exit:    0 in all cases (deny is communicated via stdout, not exit code).
# Sourced: defines decide_bash, decide_read, and main, and runs none.

# The check_every_pattern labels below spell a few directories with a
# leading tilde, intentional shorthand for the user's home directory in a
# display string, not a path shellcheck should try to expand.
# shellcheck disable=SC2088
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
# shellcheck source=lib/command_words.sh
source "${SCRIPT_DIR}/lib/command_words.sh"
# shellcheck source=lib/search_operands.sh
source "${SCRIPT_DIR}/lib/search_operands.sh"
# shellcheck source=lib/decision.sh
source "${SCRIPT_DIR}/lib/decision.sh"
# shellcheck source=lib/secret_advice.sh
source "${SCRIPT_DIR}/lib/secret_advice.sh"

# Commands that read file contents from a path argument or redirect.
readonly READ_CMDS='(cat|tac|less|more|head|tail|bat|xxd|od|strings|hexdump|grep|rg|ripgrep|sed|awk|jq|yq|nl|file|wc|md5sum|sha1sum|sha256sum|sha512sum|cksum|cp|mv|install|tar|zip|gzip|bzip2|xz|7z|openssl|base64|gpg|ssh-keygen|ssh-add)'

# Path patterns. Each is matched as an extended regex against either the
# command string or the Read target. Patterns are deliberately anchored to
# avoid bare-word false positives, and exclude `/` and whitespace so a
# pattern cannot run past one path into the next argument.
# Single quotes are intentional: this is a regex matching the
# literal characters `$HOME` in the user's bash command, not a
# variable to expand.
# shellcheck disable=SC2016
readonly DOTDIR_USERS_PREFIX='(\$HOME|~|/(Users|home|root)/[^/[:space:]]+)'
readonly SSH_PATH="${DOTDIR_USERS_PREFIX}/\.ssh/"
readonly AWS_PATH="${DOTDIR_USERS_PREFIX}/\.aws/"
readonly GNUPG_PATH="${DOTDIR_USERS_PREFIX}/\.gnupg/"
readonly KUBE_PATH="${DOTDIR_USERS_PREFIX}/\.kube/"
readonly SSH_KEY_NAME='\bid_(rsa|ed25519|ecdsa|dsa)\b'
readonly ENV_FILE='(^|[[:space:]/=])\.env(\.local|\.[^.[:space:]/]+\.local)?($|[[:space:]])'

# A private/ directory inside a dotfiles checkout. The dotfiles component
# is what anchors this: a bare private/ would deny /private/tmp and
# /private/var, and docs/private/ in any project.
readonly DOTFILES_PRIVATE='\.?dotfiles/([^[:space:]"]*/)?private/'

# A file named to be sourced for the secrets it holds, taken as a whole
# filename at both ends. rotate-secrets.sh, secrets.env.example, and
# .secrets.baseline all fall outside it and stay readable.
readonly SECRETS_FILE='(^|[[:space:]/=])(secrets\.(sh|bash|zsh|env)|[^[:space:]/=]*\.secrets)($|[[:space:]])'
readonly SECRETS_DIR='(^|[[:space:]/=])\.secrets/'

# The OR of the nine raw path patterns above, with none of the READ_CMDS or
# redirect wrapping that check_pattern adds. Every wrapped check requires
# its own path_re to match somewhere in the subject as a precondition, so a
# miss here proves none of the nine wrapped checks can fire, and the loop
# below can be skipped. None of the nine patterns leaks a bare top-level
# alternation, so joining them with `|` composes safely.
readonly ALL_PATH_PATTERNS="${SSH_PATH}|${AWS_PATH}|${GNUPG_PATH}|${KUBE_PATH}|${SSH_KEY_NAME}|${ENV_FILE}|${DOTFILES_PRIVATE}|${SECRETS_FILE}|${SECRETS_DIR}"

# Whatever else a user wants refused lives in a file in their own Claude
# directory, one fragment of a path or filename per line, with blank lines
# and # comments skipped. Each line is matched literally, so a line needs
# no escaping and cannot misfire as a regex. This is where a word too broad
# to ship for everyone, "credentials" among them, becomes a denial for the
# person who chose it.
#
# The location comes from WARDEN_BANNED_READS, else the user Claude
# directory: $CLAUDE_CONFIG_DIR/warden/banned-reads.conf, else
# ~/.claude/warden/banned-reads.conf.
#
# The file only adds. A line in it joins the patterns above and can never
# remove one, so a file that is missing, empty, or truncated leaves every
# default in force.
readonly BANNED_READS_LEAF='warden/banned-reads.conf'

# The label of the .env pattern. A refusal under it points at the non-secret
# template such a file has; no other label names a file with one.
readonly ENV_FILE_LABEL='.env / .env.local'

# Set by decide_bash and decide_read, read by every check below.
MODE=''
SUBJECT=''

# The programs of a Bash command, one per line, with the pattern operand of
# grep and rg removed (see search_without_pattern). READ_READY is 1 once it is
# built; READ_HEREDOC is 1 when the command opens a here-document, whose body
# the resolver skips.
READ_SUBJECT=''
READ_READY=0
READ_HEREDOC=0

#######################################
# Record a deny decision.
# Globals:
#   MODE, GUARD_DECISION, GUARD_REASON
# Arguments:
#   $1 - human label for the path pattern that matched.
#######################################
deny() {
  local label="$1" action advice
  advice="$(secret_advice::test_set)"
  if [[ "${MODE}" == "path" ]]; then
    action='Read would open'
  else
    action='command would read'
  fi
  if [[ "${label}" == "${ENV_FILE_LABEL}" ]]; then
    advice="To learn which keys a project needs, read its non-secret template instead, such as .env.example. ${advice}"
  fi
  decision::reach deny "Refused: ${action} a secret-shaped path (${label}). ${advice} If this is intentional, run it yourself."
}

#######################################
# Build READ_SUBJECT once: each program the command runs on a line of its
# own, as lib/command_words.sh resolves them, so a separator or a command
# name inside a quoted argument splits nothing and names nothing.
# Globals:
#   SUBJECT, READ_SUBJECT, READ_READY, READ_HEREDOC
#######################################
prepare_read_subject() {
  local line
  ((READ_READY == 0)) || return 0
  READ_READY=1
  READ_SUBJECT=''
  if command_words::opens_heredoc "${SUBJECT}"; then
    READ_HEREDOC=1
  fi
  while IFS= read -r line; do
    [[ -n "${line// /}" ]] || continue
    READ_SUBJECT+="$(search_line_without_pattern "${line}")"$'\n'
  done < <(command_words::resolve "${SUBJECT}")
}

#######################################
# Test whether a read-style command appears on the same program line as a
# secret path pattern. A command that opens a here-document is also read as
# raw text, split on the shell separators `|`, `;`, `&`, and newlines,
# because the resolver skips the body a shell fed on stdin runs.
# Globals:
#   SUBJECT, READ_SUBJECT, READ_HEREDOC
# Arguments:
#   $1 - regex for the secret path
#######################################
read_cmd_hits_path() {
  local path_re="$1" scan
  scan="\b${READ_CMDS}\b[^|;&"$'\n'"]*${path_re}"
  prepare_read_subject
  if rg -q "${scan}" <<<"${READ_SUBJECT}"; then
    return 0
  fi
  if ((READ_HEREDOC)) && rg -q "${scan}" <<<"${SUBJECT}"; then
    return 0
  fi
  return 1
}

#######################################
# Test whether a shell input redirect targets a secret path. Catches
# `cmd < path`, `cmd 0< path`, and similar.
# Globals:
#   SUBJECT
# Arguments:
#   $1 - regex for the secret path
#######################################
redirect_hits_path() {
  local path_re="$1"
  rg -q "[0-9]?<[[:space:]]*[^|;&"$'\n'"]*${path_re}" <<<"${SUBJECT}"
}

#######################################
# Test whether a Read target matches a secret path pattern.
# Globals:
#   SUBJECT
# Arguments:
#   $1 - regex for the secret path
#######################################
path_hits_pattern() {
  local path_re="$1"
  rg -q "${path_re}" <<<"${SUBJECT}"
}

#######################################
# Run the checks the active mode calls for, unless an earlier check already
# denied. Denies on the first hit.
# Globals:
#   MODE, GUARD_DECISION
# Arguments:
#   $1 - human label for the deny message
#   $2 - regex for the secret path
#######################################
check_pattern() {
  local label="$1" path_re="$2"
  ! decision::reached || return 0
  if [[ "${MODE}" == "path" ]]; then
    if path_hits_pattern "${path_re}"; then
      deny "${label}"
    fi
  elif read_cmd_hits_path "${path_re}" || redirect_hits_path "${path_re}"; then
    deny "${label}"
  fi
}

#######################################
# Run check_pattern for a built-in pattern, and skip its rg processes where
# neither text they would search holds the literal every match contains. The
# program lines count too, since resolving a command joins a path its quotes
# split. An rg configuration file can make matching ignore case, so under one
# every pattern runs.
# https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md#configuration-file
# Globals:
#   MODE, SUBJECT, READ_SUBJECT, RIPGREP_CONFIG_PATH
# Arguments:
#   $1 - human label for the deny message
#   $2 - literal text found in every match of the regex
#   $3 - regex for the secret path
#######################################
check_builtin_pattern() {
  local label="$1" literal="$2" path_re="$3"
  [[ "${MODE}" == "path" ]] || prepare_read_subject
  if [[ -n "${RIPGREP_CONFIG_PATH:-}" ||
    "${SUBJECT}"$'\n'"${READ_SUBJECT}" == *"${literal}"* ]]; then
    check_pattern "${label}" "${path_re}"
  fi
}

#######################################
# Test every pattern in the policy against the subject. The nine built-in
# patterns run behind one combined pre-check: when none of their raw path
# regexes appears anywhere in the subject, no wrapped check (which only
# adds a READ_CMDS or redirect precondition on top of the same raw regex)
# can fire either, so the whole loop is skipped. The banned-reads check
# always runs: its patterns come from a user file at runtime and are not
# part of the combined regex.
# Globals:
#   SUBJECT, ALL_PATH_PATTERNS
# Arguments:
#   None
#######################################
check_every_pattern() {
  if rg -q "${ALL_PATH_PATTERNS}" <<<"${SUBJECT}"; then
    # The first arg to each call below is a display label shown in the deny
    # message; see the file-level SC2088 disable above for the leading
    # tildes.
    check_builtin_pattern '~/.ssh' '/.ssh/' "${SSH_PATH}"
    check_builtin_pattern '~/.aws' '/.aws/' "${AWS_PATH}"
    check_builtin_pattern '~/.gnupg' '/.gnupg/' "${GNUPG_PATH}"
    check_builtin_pattern '~/.kube' '/.kube/' "${KUBE_PATH}"
    check_builtin_pattern 'SSH private key' 'id_' "${SSH_KEY_NAME}"
    check_builtin_pattern "${ENV_FILE_LABEL}" '.env' "${ENV_FILE}"
    check_builtin_pattern 'private store in a dotfiles checkout' \
      'dotfiles/' "${DOTFILES_PRIVATE}"
    check_builtin_pattern 'a file named for the secrets it holds' \
      'secrets' "${SECRETS_FILE}"
    check_builtin_pattern '.secrets directory' '.secrets/' "${SECRETS_DIR}"
  fi
  check_banned_reads
}

#######################################
# Report the banned-reads file's location.
# Globals:
#   WARDEN_BANNED_READS, CLAUDE_CONFIG_DIR, HOME, BANNED_READS_LEAF
# Outputs:
#   The path on stdout.
#######################################
banned_reads_file() {
  if [[ -n "${WARDEN_BANNED_READS:-}" ]]; then
    printf '%s\n' "${WARDEN_BANNED_READS}"
    return 0
  fi
  printf '%s/%s\n' "${CLAUDE_CONFIG_DIR:-${HOME}/.claude}" \
    "${BANNED_READS_LEAF}"
}

#######################################
# Escape every regex metacharacter in a string, so a line from the user's
# file matches the characters they wrote and nothing else.
# Arguments:
#   $1 - the literal text.
# Outputs:
#   The escaped text on stdout.
#######################################
escape_regex() {
  local text="$1" out='' char index
  for ((index = 0; index < ${#text}; index++)); do
    char="${text:index:1}"
    case "${char}" in
    [\\^\$.\[\]\|\(\)\*\+\?\{\}]) out+="\\${char}" ;;
    *) out+="${char}" ;;
    esac
  done
  printf '%s\n' "${out}"
}

#######################################
# Test each fragment the user banned against the subject, unless an earlier
# check already denied.
# Globals:
#   SUBJECT, GUARD_DECISION
# Arguments:
#   None
#######################################
check_banned_reads() {
  local file line
  ! decision::reached || return 0
  file="$(banned_reads_file)"
  [[ -r "${file}" ]] || return 0

  while IFS= read -r line || [[ -n "${line}" ]]; do
    line="${line%%#*}"
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -n "${line}" ]] || continue
    check_pattern "a fragment you banned in ${file}" "$(escape_regex "${line}")"
    ! decision::reached || break
  done <"${file}"
}

#######################################
# Judge SUBJECT in the active mode, from a fresh start.
# Globals:
#   SUBJECT, READ_SUBJECT, READ_READY, READ_HEREDOC, GUARD_DECISION,
#   GUARD_REASON
#######################################
judge_subject() {
  decision::clear
  READ_SUBJECT=''
  READ_READY=0
  READ_HEREDOC=0

  if [[ -z "${SUBJECT}" ]]; then
    return 0
  fi

  check_every_pattern
}

#######################################
# Decide on a command the Bash tool proposes.
# Globals:
#   MODE, SUBJECT, GUARD_DECISION, GUARD_REASON
# Arguments:
#   $1 - the command.
#######################################
decide_bash() {
  MODE='command'
  SUBJECT="$1"
  judge_subject
}

#######################################
# Decide on a path the Read tool proposes to open.
# Globals:
#   MODE, SUBJECT, GUARD_DECISION, GUARD_REASON
# Arguments:
#   $1 - the file path.
#######################################
decide_read() {
  MODE='path'
  SUBJECT="$1"
  judge_subject
}

main() {
  local input tool_name subject
  input="$(cat)"
  tool_name="$(jq -r '.tool_name // ""' <<<"${input}")"

  case "${tool_name}" in
  Bash)
    subject="$(jq -r '.tool_input.command // ""' <<<"${input}")"
    decide_bash "${subject}"
    ;;
  Read)
    subject="$(jq -r '.tool_input.file_path // ""' <<<"${input}")"
    decide_read "${subject}"
    ;;
  *)
    return 0
    ;;
  esac
  decision::print
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
