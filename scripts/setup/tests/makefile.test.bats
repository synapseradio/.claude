#!/usr/bin/env bats
#
# The root Makefile is the project command surface. `make` runs under
# /usr/bin/make (GNU Make 3.81). uv and bash are stubs that log their argv to
# CALL_LOG, one word per line, so a case sees which words each recipe passes.

export BATS_TEST_TIMEOUT=10

bats_require_minimum_version 1.5.0

setup_file() {
  export STUB="${BATS_FILE_TMPDIR}/argv-logger"
  cat >"${STUB}" <<'EOF'
#!/bin/bash
printf '%s\n' "${0##*/}" "$@" >>"${CALL_LOG}"
EOF
  chmod +x "${STUB}"
  CALL_LOG=/dev/null "${STUB}"
}

setup() {
  export HOME="${BATS_TEST_TMPDIR}/home"
  export XDG_CONFIG_HOME="${HOME}/.config"
  export XDG_DATA_HOME="${HOME}/.local/share"
  export XDG_STATE_HOME="${HOME}/.local/state"
  export XDG_CACHE_HOME="${HOME}/.cache"
  export GIT_CONFIG_GLOBAL="${HOME}/gitconfig"
  export GIT_CONFIG_NOSYSTEM=1
  export CALL_LOG="${BATS_TEST_TMPDIR}/calls.log"
  mkdir -p "${HOME}" "${BATS_TEST_TMPDIR}/bin"
  : >"${GIT_CONFIG_GLOBAL}"
  : >"${CALL_LOG}"
  ln -s "${STUB}" "${BATS_TEST_TMPDIR}/bin/uv"
  ln -s "${STUB}" "${BATS_TEST_TMPDIR}/bin/bash"
  PATH="${BATS_TEST_TMPDIR}/bin:${PATH}"
  unset ARGS MSG MAKEFLAGS MFLAGS GNUMAKEFLAGS MAKELEVEL
  REPO="$(cd "${BATS_TEST_DIRNAME}/../../.." && pwd)"
  MAKE=/usr/bin/make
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

@test "plain make lists every target with its description and exits 0" {
  run -0 "${MAKE}" -C "${REPO}"
  check_help_lists_every_target
}

@test "make help lists every target with its description and exits 0" {
  run -0 "${MAKE}" -C "${REPO}" help
  check_help_lists_every_target
}

@test "make test hands the runner each ARGS word as its own argument" {
  run -0 "${MAKE}" -C "${REPO}" test ARGS="a 'b c'"
  [ "$(<"${CALL_LOG}")" = "$(printf '%s\n' uv run --frozen python \
    scripts/verify/cli.py test a 'b c')" ]
}

@test "make lint, fmt, and verify hand the runner each ARGS word as its own argument" {
  local target
  for target in lint fmt verify; do
    : >"${CALL_LOG}"
    run -0 "${MAKE}" -C "${REPO}" "${target}" ARGS="a 'b c'"
    [ "$(<"${CALL_LOG}")" = "$(printf '%s\n' uv run --frozen python \
      scripts/verify/cli.py "${target}" a 'b c')" ]
  done
}

@test "make project hands render.sh each ARGS word as its own argument" {
  run -0 "${MAKE}" -C "${REPO}" project ARGS="a 'b c'"
  [ "$(<"${CALL_LOG}")" = "$(printf '%s\n' bash scripts/render.sh project \
    a 'b c')" ]
}

@test "make suites asks the runner for the manifest as JSON" {
  run -0 "${MAKE}" -C "${REPO}" suites
  [ "$(<"${CALL_LOG}")" = "$(printf '%s\n' uv run --frozen python \
    scripts/verify/cli.py list --json)" ]
}

@test "make commit-msg without MSG names the missing variable and exits 2" {
  run -2 --separate-stderr "${MAKE}" -C "${REPO}" commit-msg
  [[ "${stderr}" == *"make commit-msg needs MSG=<file>"* ]]
  [ ! -s "${CALL_LOG}" ]
}

@test "make commit-msg with MSG checks that file through the dotfiles checker" {
  run -0 "${MAKE}" -C "${REPO}" commit-msg MSG=msg.txt
  [ "$(<"${CALL_LOG}")" = "$(printf '%s\n' uv run --quiet --script \
    "${HOME}/.dotfiles/tools/commit-msg/commit_msg.py" check msg.txt)" ]
}

@test "make setup, tools, render, and render-check run their script subcommand" {
  local pair target sub script
  for pair in setup:deps tools:tools render:render render-check:check; do
    target="${pair%%:*}"
    sub="${pair##*:}"
    : >"${CALL_LOG}"
    run -0 "${MAKE}" -C "${REPO}" "${target}"
    case "${target}" in
    setup | tools) script=scripts/setup.sh ;;
    *) script=scripts/render.sh ;;
    esac
    [ "$(<"${CALL_LOG}")" = "$(printf '%s\n' bash "${script}" "${sub}")" ]
  done
}

@test "an unknown target exits 2" {
  run -2 "${MAKE}" -C "${REPO}" no-such-target
}
