#!/usr/bin/env bats
#
# Tests for deny-sleep.sh, the PreToolUse Bash guard that judges sleep by its
# duration: a total of 60 seconds or less warns, anything longer or unreadable
# is denied.
#
# The denial cases cover sleep at each command position: alone, after a
# separator, inside a loop body, and named by path, and each duration the
# guard cannot count as short. The warning cases cover each form of a short
# duration. The silent cases cover a word that only contains sleep and a
# mention inside a quoted argument.

# Single quotes are intentional throughout: the guard has to receive the
# literal text, never its expansion (SC2016).
# shellcheck disable=SC2016

setup_file() {
  export BATS_TEST_TIMEOUT=10
}

setup() {
  load "${BATS_TEST_DIRNAME}/hook-helper.bash"
  load_guard deny-sleep
  isolate_home
}

@test "a long sleep is denied at each command position and behind each wrapper" {
  local -a forms=(
    'sleep 90'
    'sleep 90 && gh run view 123'
    'npm run build; sleep 90'
    'until curl -sf localhost:3000; do sleep 90; done'
    'if true; then sleep 90; fi'
    $'npm start &\nsleep 90'
    '/bin/sleep 90'
    '(sleep 90)'
    'make && sleep 90'
    'echo "$(sleep 90)"'
    'nohup sleep 90 &'
    "bash -c 'sleep 90'"
    'FOO=1 sleep 90'
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies "${form}"
  done
}

@test "a sleep that waits past 60 seconds or that the guard cannot read is denied" {
  local -a forms=(
    'sleep 61'
    'sleep 60.01'
    'sleep 60.0000001'
    'sleep 2m'
    'sleep 1.5m'
    'sleep 1h'
    'sleep 1d'
    'sleep 30 31'
    'sleep 99999999999999999999'
    'sleep infinity'
    'sleep inf'
    'sleep $DELAY'
    'sleep "${DELAY}"'
    'sleep "$(cat delay.txt)"'
    'sleep $(cat delay.txt)'
    'sleep `cat delay.txt`'
    'sleep 5$(cat delay.txt)'
    'sleep 1 "$(cat delay.txt)"'
    'sleep'
    'sleep 5x'
    'sleep -1'
    'sleep 1e2'
    'sleep 0x10'
    'sleep 5 >/dev/null; sleep'
    'sleep 1 2>&1 | sleep 90'
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies "${form}"
  done
}

@test "a command with one short sleep and one long sleep is denied" {
  assert_denies 'sleep 1; sleep 90'
  assert_denies 'sleep 90; sleep 1'
  assert_denies 'until curl -sf localhost:3000; do sleep 1; done; sleep 2m'
}

@test "a sleep that waits 60 seconds or less runs with a warning" {
  local -a forms=(
    'sleep 5'
    'sleep 0.5'
    'sleep .5'
    'sleep 1m'
    'sleep 60'
    'sleep 60s'
    'sleep 60.000000'
    'sleep 0.0166666m'
    'sleep 08'
    'sleep 0'
    'sleep 30 30'
    'sleep 0.5m 0.5m'
    'sleep 5 >/dev/null 2>&1'
    'sleep 5 > /dev/null'
    'sleep 40 && sleep 40'
    'sleep 5 && gh run view 123'
    'until curl -sf localhost:3000; do sleep 1; done'
    '/bin/sleep 1'
    "bash -c 'sleep 5'"
    'echo "$(sleep 5)"'
    'FOO=$(date) sleep 5'
  )
  local form
  for form in "${forms[@]}"; do
    assert_warns "${form}" run_in_background
  done
}

@test "the warning quotes the sleep line it is about" {
  assert_warns 'make && sleep 30 30 && make test' 'sleep 30 30'
}

@test "sleep named as text, inside a path, or as part of a longer word stays silent" {
  local -a forms=(
    'grep -rn sleepy src/'
    "grep -rn 'sleep 5' scripts/"
    'cat docs/sleep-timing.md'
    ''
    "rg -n '(git|sleep)[ ]' /x"
    "grep -E 'make;sleep|wait' scripts/"
    'rg -n "&& sleep 5" scripts/'
  )
  local form
  for form in "${forms[@]}"; do
    assert_silent "${form}"
  done
}

@test "an envelope proposing a long sleep prints a PreToolUse denial" {
  assert_main_prints deny '{"tool_name":"Bash","tool_input":{"command":"sleep 90"}}'
}

@test "an envelope proposing a short sleep prints a warning with no permission decision" {
  assert_main_warns 'sleep 5' '{"tool_name":"Bash","tool_input":{"command":"sleep 5"}}'
}
