#!/usr/bin/env bats
#
# Tests for hooks/lib/decision.sh, the library through which every guard
# reaches its decision. A guard denies or stays silent; the library accepts no
# other decision.

bats_require_minimum_version 1.5.0

setup_file() {
  export BATS_TEST_TIMEOUT=10
}

setup() {
  load "${BATS_TEST_DIRNAME}/hook-helper.bash"
  isolate_home
  # shellcheck source=../hooks/lib/decision.sh
  source "${BATS_TEST_DIRNAME}/../hooks/lib/decision.sh"
  decision::clear
}

@test "a denial is recorded and printed with its reason" {
  decision::reach deny 'not allowed'
  [ "${GUARD_DECISION}" = deny ]
  [ "$(decision::print | jq -r '.hookSpecificOutput.permissionDecision')" = deny ]
  [ "$(decision::print | jq -r '.hookSpecificOutput.permissionDecisionReason')" = 'not allowed' ]
}

@test "a warning prints context for the agent and a message for the user, with no permission decision" {
  decision::warn "check \$IMAGE"
  [ -z "${GUARD_DECISION}" ]
  run -0 decision::print
  jq -e '(has("permissionDecision") | not)
    and (.hookSpecificOutput | has("permissionDecision") | not)
    and .hookSpecificOutput.hookEventName == "PreToolUse"
    and .hookSpecificOutput.additionalContext == "check $IMAGE"
    and .systemMessage == "check $IMAGE"' <<<"${output}" >/dev/null
}

@test "a denial outranks a warning" {
  decision::warn "check \$IMAGE"
  decision::reach deny 'not allowed'
  run -0 decision::print
  [ "$(jq -r '.hookSpecificOutput.permissionDecision' <<<"${output}")" = deny ]
  [ "$(jq 'has("systemMessage")' <<<"${output}")" = false ]
}

@test "ask is no decision a guard can reach" {
  local status=0
  decision::reach ask 'confirm first' 2>/dev/null || status=$?
  [ "${status}" -eq 1 ]
  [ -z "${GUARD_DECISION}" ]
  [ -z "$(decision::print)" ]
}
