#!/bin/bash
#
# Library for the warden guard that judges a sleep by its duration. Source it;
# it defines functions and one constant only. Uses only what /bin/bash 3.2 on
# macOS offers: its arithmetic is integer only, so a duration is counted in
# millionths of a second.
#
# A duration the library reads is a number with an optional decimal part and
# an optional suffix, as GNU and BSD sleep take it: s for seconds (the
# default), m, h, or d. Anything else is unreadable: infinity, an exponent,
# a hex number, an option, a variable, a command substitution, or text.

# The longest total wait, in millionths of a second, that a sleep may sum to
# and still pass as short.
readonly SLEEP_LIMIT_MICROS=60000000

#######################################
# Read one sleep operand into millionths of a second.
# Globals:
#   SLEEP_OPERAND_MICROS
# Arguments:
#   $1 - the operand.
# Returns:
#   0 and the value in SLEEP_OPERAND_MICROS, or 1 where the operand is
#   unreadable or has more than six digits before its decimal point.
#######################################
sleep_duration::operand_micros() {
  local operand="$1" whole fraction rest unit multiplier
  local pattern='^([0-9]*)(\.([0-9]*))?([smhd]?)$'
  [[ "${operand}" =~ ${pattern} ]] || return 1
  whole="${BASH_REMATCH[1]}"
  fraction="${BASH_REMATCH[3]}"
  unit="${BASH_REMATCH[4]}"
  [[ -n "${whole}${fraction}" ]] || return 1

  # Leading zeros go so no digit string reads as octal; a long whole part
  # would overflow the arithmetic, and no short wait has one.
  whole="${whole#"${whole%%[!0]*}"}"
  ((${#whole} <= 6)) || return 1

  # The fraction keeps its first six digits, rounded up where any later digit
  # is not zero, so a wait is never counted shorter than it is.
  rest="${fraction:6}"
  fraction="${fraction}000000"
  fraction="${fraction:0:6}"

  case "${unit}" in
  m) multiplier=60 ;;
  h) multiplier=3600 ;;
  d) multiplier=86400 ;;
  *) multiplier=1 ;;
  esac

  SLEEP_OPERAND_MICROS=$(((${whole:-0} * 1000000 + 10#${fraction}) * multiplier))
  if [[ "${rest}" == *[1-9]* ]]; then
    SLEEP_OPERAND_MICROS=$((SLEEP_OPERAND_MICROS + multiplier))
  fi
}

#######################################
# Say whether a sleep's operands sum to the limit or less. A redirection on
# the line, as 2>&1 or > file, waits for nothing and is skipped.
# Globals:
#   SLEEP_LIMIT_MICROS, SLEEP_OPERAND_MICROS
# Arguments:
#   $1 - the program line, "sleep" and then its operands.
# Returns:
#   0 when every operand is readable, there is at least one, and their sum is
#   within the limit; 1 otherwise.
#######################################
sleep_duration::within_limit() {
  local word total=0 operands=0 skip_next=0
  local redirect='^([0-9]*|&)(>>?|<)(.*)$'
  local -a words
  IFS=' ' read -r -a words <<<"$1"
  ((${#words[@]} > 1)) || return 1

  for word in "${words[@]:1}"; do
    if ((skip_next)); then
      skip_next=0
      continue
    fi
    if [[ "${word}" =~ ${redirect} ]]; then
      # An operator alone takes the next word as its target.
      [[ -n "${BASH_REMATCH[3]}" ]] || skip_next=1
      continue
    fi
    sleep_duration::operand_micros "${word}" || return 1
    total=$((total + SLEEP_OPERAND_MICROS))
    operands=$((operands + 1))
    ((total <= SLEEP_LIMIT_MICROS)) || return 1
  done
  ((operands > 0))
}
