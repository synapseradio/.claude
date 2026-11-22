#!/usr/bin/env bats
#
# Setup counts the deny rules it would add before it adds any.
#
# The expected counts come from docs/design.md: setup merges seven deny rules
# into settings.base.json and removes none, so the number it reports is seven
# minus however many the floor already holds.

bats_require_minimum_version 1.5.0

export BATS_TEST_TIMEOUT=10

setup() {
  load 'helpers/fixture'
  fixture_setup
  REPO="${HARNESS_TEST_DIR}/repo"
  mkdir -p "${REPO}/features"
  git -C "${REPO}" init -q
  cp -R "${HARNESS_PLUGIN_DIR}" "${REPO}/features/harness-config"
  export CLAUDE_PLUGIN_ROOT="${REPO}/features/harness-config"
  SCRIPTS="${CLAUDE_PLUGIN_ROOT}/scripts"
}

teardown() {
  fixture_teardown
}

# bats test_tags=unit
@test "setup dry run reports seven deny rules to add when the floor holds none" {
  run bash "${SCRIPTS}/harness-setup.sh" --dry-run
  [ "${status}" -eq 0 ]
  [[ "${output}" == *"would-add"*"7 deny rule(s)"* ]]
}

# bats test_tags=unit
@test "setup dry run reports only the deny rules the floor lacks" {
  jq '.permissions.deny = ["Read(**/settings.json)", "Read(~/.claude/plugins/data/**)"]' \
    "${CLAUDE_CONFIG_DIR}/settings.base.json" >"${CLAUDE_CONFIG_DIR}/base.tmp"
  mv "${CLAUDE_CONFIG_DIR}/base.tmp" "${CLAUDE_CONFIG_DIR}/settings.base.json"
  run bash "${SCRIPTS}/harness-setup.sh" --dry-run
  [ "${status}" -eq 0 ]
  [[ "${output}" == *"would-add"*"5 deny rule(s)"* ]]
}

# bats test_tags=unit
@test "setup dry run reports every deny rule present when the floor holds all seven" {
  jq '.permissions.deny = [
    "Read(**/settings.json)",
    "Read(!/settings.json)",
    "Read(**/settings.*.json)",
    "Read(!settings.base.json)",
    "Read(~/.claude/agents/**)",
    "Read(**/.claude/agents/**)",
    "Read(~/.claude/plugins/data/**)"
  ]' "${CLAUDE_CONFIG_DIR}/settings.base.json" >"${CLAUDE_CONFIG_DIR}/base.tmp"
  mv "${CLAUDE_CONFIG_DIR}/base.tmp" "${CLAUDE_CONFIG_DIR}/settings.base.json"
  run bash "${SCRIPTS}/harness-setup.sh" --dry-run
  [ "${status}" -eq 0 ]
  [[ "${output}" == *"deny-rules"*"already present"* ]]
}

# bats test_tags=integration
@test "setup appends the deny rules after the floor's own and reorders none" {
  jq '.permissions.deny = ["Bash(sudo *)", "Bash(rm -rf /*)", "Read(~/.claude/plugins/data/**)"]' \
    "${CLAUDE_CONFIG_DIR}/settings.base.json" >"${CLAUDE_CONFIG_DIR}/base.tmp"
  mv "${CLAUDE_CONFIG_DIR}/base.tmp" "${CLAUDE_CONFIG_DIR}/settings.base.json"
  run bash "${SCRIPTS}/harness-setup.sh"
  [ "${status}" -eq 0 ]
  run jq -c '.permissions.deny' "${CLAUDE_CONFIG_DIR}/settings.base.json"
  # The floor's own order survives, "sudo" ahead of "rm" ahead of the rule it
  # already held, and the six it lacked follow in the fragment's order.
  [ "${output}" = '["Bash(sudo *)","Bash(rm -rf /*)","Read(~/.claude/plugins/data/**)","Read(**/settings.json)","Read(!/settings.json)","Read(**/settings.*.json)","Read(!settings.base.json)","Read(~/.claude/agents/**)","Read(**/.claude/agents/**)"]' ]
}

# bats test_tags=integration
@test "setup lists each negation after the rule it carves from" {
  export HOME="${BATS_TEST_TMPDIR}/home"
  export XDG_CONFIG_HOME="${HOME}/.config"
  export XDG_DATA_HOME="${HOME}/.local/share"
  export XDG_STATE_HOME="${HOME}/.local/state"
  export XDG_CACHE_HOME="${HOME}/.cache"
  export GIT_CONFIG_GLOBAL="${HOME}/gitconfig"
  export GIT_CONFIG_NOSYSTEM=1
  mkdir -p "${HOME}"
  : >"${GIT_CONFIG_GLOBAL}"
  jq '.permissions.deny = ["Read(~/.claude/agents/**)", "Bash(sudo *)"]' \
    "${CLAUDE_CONFIG_DIR}/settings.base.json" >"${CLAUDE_CONFIG_DIR}/base.tmp"
  mv "${CLAUDE_CONFIG_DIR}/base.tmp" "${CLAUDE_CONFIG_DIR}/settings.base.json"
  run bash "${SCRIPTS}/harness-setup.sh"
  [ "${status}" -eq 0 ]
  # A `!` rule carves only from rules listed before it, so a negation ahead of
  # its target would carve nothing.
  run jq -e '
    .permissions.deny as $deny
    | ($deny | index("Read(**/settings.json)")) as $json
    | ($deny | index("Read(!/settings.json)")) as $json_carve
    | ($deny | index("Read(**/settings.*.json)")) as $glob
    | ($deny | index("Read(!settings.base.json)")) as $base_carve
    | $json != null and $glob != null
      and $json_carve > $json and $base_carve > $glob
  ' "${CLAUDE_CONFIG_DIR}/settings.base.json"
  [ "${status}" -eq 0 ]
}
