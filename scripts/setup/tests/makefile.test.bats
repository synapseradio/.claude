#!/usr/bin/env bats
#
# The root Makefile is the project command surface. `make` runs under
# /usr/bin/make (GNU Make 3.81). uv and bash are stubs that log each argv word
# on a line of their own to CALL_LOG, so a case sees which words each recipe
# passes.

export BATS_TEST_TIMEOUT=10

bats_require_minimum_version 1.5.0

setup_file() {
  load '../../tests/test_helper'
  build_stub_once
  export STUB_LOG_ARGV=1
}

setup() {
  load '../../tests/test_helper'
  setup_sandbox_test_env
  write_stub uv </dev/null
  write_stub bash </dev/null
  unset ARGS MSG MAKEFLAGS MFLAGS GNUMAKEFLAGS MAKELEVEL
  REPO="$(cd "${BATS_TEST_DIRNAME}/../../.." && pwd)"
  MAKE=/usr/bin/make
  cd "${REPO}" || return 1
}

# Succeed when one output line starts with the target and a description.
has_help_line() {
  local target="$1" line
  for line in "${lines[@]}"; do
    if [[ "${line}" =~ ^"${target}"[[:space:]]+[^[:space:]] ]]; then
      return 0
    fi
  done
  return 1
}

check_help_lists_every_target() {
  local target
  [ "${status}" -eq 0 ]
  for target in help test lint fmt verify suites commit-msg setup tools \
    render render-check project; do
    has_help_line "${target}" || {
      echo "no help line for ${target}" >&2
      return 1
    }
  done
  [ "${#lines[@]}" -eq 12 ]
}

# Run make for a target that takes ARGS and expect the verify runner to get
# each ARGS word as its own argument.
check_runner_target() {
  local target="$1"
  run -0 "${MAKE}" "${target}" ARGS="a 'b c'"
  assert_calls uv run --frozen python scripts/verify/cli.py "${target}" a 'b c'
}

# Run make for a target without arguments and expect bash to run the script
# with the given subcommand. Arguments: the target, the script, the subcommand.
check_script_target() {
  run -0 "${MAKE}" "$1"
  assert_calls bash "$2" "$3"
}

@test "plain make lists every target with its description and exits 0" {
  run -0 "${MAKE}"
  check_help_lists_every_target
}

@test "make help lists every target with its description and exits 0" {
  run -0 "${MAKE}" help
  check_help_lists_every_target
}

bats_test_function --description \
  "make test hands the runner each ARGS word as its own argument" \
  -- check_runner_target test
bats_test_function --description \
  "make lint hands the runner each ARGS word as its own argument" \
  -- check_runner_target lint
bats_test_function --description \
  "make fmt hands the runner each ARGS word as its own argument" \
  -- check_runner_target fmt
bats_test_function --description \
  "make verify hands the runner each ARGS word as its own argument" \
  -- check_runner_target verify

@test "make project hands render.sh each ARGS word as its own argument" {
  run -0 "${MAKE}" project ARGS="a 'b c'"
  assert_calls bash scripts/render.sh project a 'b c'
}

@test "make suites asks the runner for the manifest as JSON" {
  run -0 "${MAKE}" suites
  assert_calls uv run --frozen python scripts/verify/cli.py list --json
}

@test "make commit-msg without MSG names the missing variable and exits 2" {
  run -2 --separate-stderr "${MAKE}" commit-msg
  [[ "${stderr}" == *"make commit-msg needs MSG=<file>"* ]]
  [ ! -s "${CALL_LOG}" ]
}

@test "make commit-msg with MSG checks that file through the dotfiles checker" {
  run -0 "${MAKE}" commit-msg MSG=msg.txt
  assert_calls uv run --quiet --script \
    "${HOME}/.dotfiles/tools/commit-msg/commit_msg.py" check msg.txt
}

bats_test_function --description "make setup runs setup.sh deps" \
  -- check_script_target setup scripts/setup.sh deps
bats_test_function --description "make tools runs setup.sh tools" \
  -- check_script_target tools scripts/setup.sh tools
bats_test_function --description "make render runs render.sh render" \
  -- check_script_target render scripts/render.sh render
bats_test_function --description "make render-check runs render.sh check" \
  -- check_script_target render-check scripts/render.sh check

@test "an unknown target exits 2" {
  run -2 "${MAKE}" no-such-target
}
