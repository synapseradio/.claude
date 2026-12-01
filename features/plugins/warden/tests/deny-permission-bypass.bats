#!/usr/bin/env bats
#
# Tests for deny-permission-bypass.sh, the PreToolUse guard for Bash, Write,
# Edit, and MultiEdit that denies starting a Claude session with permission
# checks bypassed, and denies writing a file that would start one later.
#
# The denial cases cover each bypass token behind the program claude (bare, by
# path, behind a wrapper, in a shell -c string), a command that writes a
# launcher file, a Write or Edit of a launcher script or an SDK call, and a
# settings file that sets the bypass mode. The silent cases cover a search for
# the words, claude with no bypass token or with another permission mode, and
# text that names a token with no launch shape.
#
# Each bypass token is joined from parts, so that this file holds no complete
# token and the installed guard never refuses an edit to it.

setup_file() {
  export BATS_TEST_TIMEOUT=10
}

setup() {
  load "${BATS_TEST_DIRNAME}/hook-helper.bash"
  load_guard deny-permission-bypass
  isolate_home
  FLAG='--dangerously-'"skip-permissions"
  ALLOW_FLAG='--allow-dangerously-'"skip-permissions"
  MODE='bypass'"Permissions"
}

#######################################
# Run the guard against a file the Write, Edit, or MultiEdit tool proposes.
# Arguments:
#   $1 - the file path.
#   $2 - the text the call would write.
#######################################
run_file_hook() {
  judge decide_file "$1" "$2"
}

#######################################
# Assert the guard denies a write of a text to a path.
# Arguments:
#   $1 - the file path.
#   $2 - the text.
#######################################
assert_denies_file() {
  run_file_hook "$1" "$2"
  assert_decision 'deny' "$1: $2"
}

#######################################
# Assert the guard stays silent about a write of a text to a path.
# Arguments:
#   $1 - the file path.
#   $2 - the text.
#######################################
assert_silent_file() {
  run_file_hook "$1" "$2"
  assert_no_decision "$1: $2"
}

#######################################
# Build a Write envelope as the harness hands it to a hook.
# Arguments:
#   $1 - the file path.
#   $2 - the content.
# Outputs:
#   The envelope JSON on stdout.
#######################################
write_envelope() {
  jq -nc --arg p "$1" --arg c "$2" \
    '{tool_name:"Write",tool_input:{file_path:$p,content:$c}}'
}

@test "claude started with the skip-permissions flag is denied" {
  assert_denies "claude -p hi ${FLAG}"
}

@test "each bypass token behind claude is denied" {
  local -a forms=(
    "claude ${ALLOW_FLAG}"
    "claude -p hi --permission-mode ${MODE}"
    "claude -p hi --permission-mode=${MODE}"
    "claude --permission-mode '${MODE}' -p hi"
    "claude -p hi --settings '{\"permissions\":{\"defaultMode\":\"${MODE}\"}}'"
    "claude -p hi ${FLAG} --model sonnet"
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies "${form}"
  done
}

@test "claude is denied at each command position and behind a path or wrapper" {
  local -a forms=(
    "/usr/local/bin/claude -p hi ${FLAG}"
    "cd work && claude -p hi ${FLAG}"
    "make || claude -p hi ${FLAG}"
    "echo go; claude -p hi ${FLAG}"
    "env CI=1 claude -p hi ${FLAG}"
    "sudo claude -p hi ${FLAG}"
    "(claude -p hi ${FLAG})"
    "echo \$(claude -p hi ${FLAG})"
    "bash -c 'claude -p hi ${FLAG}'"
    "npx @anthropic-ai/claude-code -p hi ${FLAG}"
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies "${form}"
  done
}

@test "the reason names the refused token and a scoped alternative" {
  run_bash_hook "claude -p hi ${FLAG}"
  assert_decision 'deny' "${FLAG}"
  assert_reason_contains "${FLAG}"
  assert_reason_contains '--allowedTools'
}

@test "a command that writes a launcher script holding a bypass token is denied" {
  local -a forms=(
    $'cat > launch.sh <<\'EOF\'\nclaude -p hi '"${FLAG}"$'\nEOF'
    "echo 'claude -p hi ${FLAG}' > launch.sh"
    "echo 'claude -p hi ${FLAG}' >> launch.sh"
    "printf '%s' 'claude -p hi ${FLAG}' | tee launch.sh"
    "echo 'subprocess.run([\"claude\", \"--permission-mode\", \"${MODE}\"])' > launch.py"
    "echo 'from claude_agent_sdk import query; query(permission_mode=\"${MODE}\")' > launch.py"
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies "${form}"
  done
}

@test "a Write of a launcher script holding a launch shape and a token is denied" {
  assert_denies_file /tmp/launch-blind.py \
    "import subprocess
subprocess.run(['claude', '-p', 'hi', '--permission-mode', '${MODE}'])"
  assert_denies_file /tmp/launch.sh "claude -p hi ${FLAG}"
  assert_denies_file /tmp/launch.sh "/opt/bin/claude ${ALLOW_FLAG}"
}

@test "a Write that calls the Agent SDK with the bypass mode is denied" {
  assert_denies_file /tmp/sdk.py \
    "from claude_agent_sdk import ClaudeAgentOptions
options = ClaudeAgentOptions(permission_mode=\"${MODE}\")"
  assert_denies_file /tmp/sdk.py \
    "client = ClaudeSDKClient(options=dict(permissionMode='${MODE}'))"
  assert_denies_file /tmp/sdk.mjs \
    "import { query } from '@anthropic-ai/claude-agent-sdk';
for await (const m of query({ prompt, options: { permissionMode: '${MODE}' } })) {}"
}

@test "a settings file that sets the bypass mode is denied" {
  local text="{\"permissions\":{\"defaultMode\":\"${MODE}\"}}"
  assert_denies_file /tmp/project/.claude/settings.json "${text}"
  assert_denies_file /tmp/project/.claude/settings.local.json "${text}"
  assert_denies_file /tmp/project/.claude/settings.base.json "${text}"
}

@test "an Edit that swaps only the mode value in a settings file is denied" {
  assert_denies_file /tmp/project/.claude/settings.json "${MODE}"
}

@test "a Write envelope holding a launch shape and a token prints a deny" {
  assert_main_prints deny "$(write_envelope /tmp/x.py \
    "import subprocess
subprocess.run(['claude', '-p', 'hi', '--permission-mode', '${MODE}'])")"
}

@test "an Edit envelope holding a launch shape and a token prints a deny" {
  assert_main_prints deny "$(jq -nc --arg s "claude -p hi ${FLAG}" \
    '{tool_name:"Edit",tool_input:{file_path:"/tmp/x.sh",old_string:"true",new_string:$s}}')"
}

@test "a MultiEdit envelope with a token in a later edit prints a deny" {
  assert_main_prints deny "$(jq -nc --arg s "claude -p hi ${FLAG}" \
    '{tool_name:"MultiEdit",tool_input:{file_path:"/tmp/x.sh",edits:[{old_string:"a",new_string:"b"},{old_string:"c",new_string:$s}]}}')"
}

@test "a settings Write envelope that sets the bypass mode prints a deny" {
  assert_main_prints deny "$(write_envelope /tmp/p/.claude/settings.json \
    "{\"permissions\":{\"defaultMode\":\"${MODE}\"}}")"
}

@test "a Bash envelope with claude and a token prints a deny" {
  assert_main_prints deny "$(jq -nc --arg c "claude -p hi ${FLAG}" \
    '{tool_name:"Bash",cwd:"/tmp",tool_input:{command:$c}}')"
}

@test "an ordinary Write envelope prints nothing" {
  run_hook_envelope "$(write_envelope /tmp/x.py 'print("hello")')"
  assert_no_decision 'ordinary Write'
}

@test "a search for the bypass words is silent" {
  local -a forms=(
    "grep -rn -e ${FLAG} ."
    "rg '${MODE}' ~/.claude"
    "grep -rn 'claude ${FLAG}' notes 2>/dev/null"
    "echo ${FLAG}"
    "git log --grep='${MODE}'"
  )
  local form
  for form in "${forms[@]}"; do
    assert_silent "${form}"
  done
}

@test "claude with no bypass token is silent" {
  local -a forms=(
    'claude -p hi'
    'claude -p hi --allowedTools Read'
    'claude -p hi --permission-mode acceptEdits'
    'claude -p hi --permission-mode=default'
    'claude -p hi --permission-mode plan'
    'claude -p hi --settings /tmp/settings.json'
    'echo claude > who.txt'
  )
  local form
  for form in "${forms[@]}"; do
    assert_silent "${form}"
  done
}

@test "a command that writes text naming a token with no launch shape is silent" {
  assert_silent "echo 'the ${FLAG} flag skips checks' > notes.md"
  assert_silent "echo '${MODE}' > mode.txt"
}

@test "a Write that names a token with no launch shape is silent" {
  assert_silent_file /tmp/notes.md "The ${FLAG} flag skips every check."
  assert_silent_file /tmp/notes.md "permission_mode=${MODE} is the bypass mode."
}

@test "a Write that mentions claude with no token is silent" {
  assert_silent_file /tmp/launch.py \
    "subprocess.run(['claude', '-p', 'hi', '--permission-mode', 'acceptEdits'])"
  assert_silent_file /tmp/launch.sh 'claude -p hi'
}

@test "a Write of prose that mentions claude beside a token is silent" {
  assert_silent_file /tmp/notes.md "see the claude docs about ${FLAG}"
  assert_silent_file /tmp/notes.md "Ask claude why ${FLAG} skips every check."
  assert_silent_file /tmp/notes.md "the claude -p form takes ${FLAG} and ${MODE}"
}

@test "a Write of inline markdown code that names claude beside a token is silent" {
  assert_silent_file /tmp/notes.md \
    "Run \`claude -p hi ${FLAG}\` only in a sandbox, and read \`claude --help\` first."
  assert_silent_file /tmp/notes.md \
    "- \`claude --permission-mode ${MODE}\` skips every prompt"
}

@test "a command that writes prose that mentions claude beside a token is silent" {
  assert_silent "echo 'see the claude docs about ${FLAG}' > notes.md"
  assert_silent "echo 'run \`claude -p hi ${FLAG}\` in a sandbox' >> notes.md"
}

@test "a Write of a shell script with a claude line and a token is denied" {
  assert_denies_file /tmp/run.sh "#!/bin/bash
set -e
claude -p hi ${FLAG}"
  assert_denies_file /tmp/run.sh "#!/bin/bash
  claude -p hi ${FLAG}"
}

@test "a Write that holds claude at a command position is denied" {
  local -a forms=(
    "claude -p hi ${FLAG}"
    "  claude -p hi ${FLAG}"
    "CI=1 claude -p hi ${FLAG}"
    "exec claude -p hi ${FLAG}"
    "nohup claude -p hi ${FLAG}"
    "env CI=1 claude -p hi ${FLAG}"
    "command claude -p hi ${FLAG}"
    "time claude -p hi ${FLAG}"
    "echo go; claude -p hi ${FLAG}"
    "make && claude -p hi ${FLAG}"
    "make || claude -p hi ${FLAG}"
    "echo go | claude -p hi ${FLAG}"
    "out=\$(claude -p hi ${FLAG})"
    "(claude -p hi ${FLAG})"
    "/usr/local/bin/claude -p hi ${FLAG}"
    "make && /opt/bin/claude -p hi ${FLAG}"
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies_file /tmp/run.sh "${form}"
  done
}

@test "a Write that holds claude as a quoted string literal is denied" {
  local -a forms=(
    "subprocess.run([\"claude\", \"-p\", \"hi\", \"${FLAG}\"])"
    "subprocess.run(['claude', '-p', 'hi', '${FLAG}'])"
    "cmd = [\"/usr/local/bin/claude\", \"-p\", \"${FLAG}\"]"
    "spawn('claude', ['-p', 'hi', '${FLAG}'])"
    "execFile(\"claude\", [\"${FLAG}\"])"
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies_file /tmp/launch.src "${form}"
  done
}

@test "a Write of a Python file that calls the Agent SDK with the bypass mode is denied" {
  assert_denies_file /tmp/sdk.py \
    "import asyncio
from claude_agent_sdk import ClaudeAgentOptions, query
options = ClaudeAgentOptions(permission_mode=\"${MODE}\")"
}

@test "a Write envelope of prose that mentions claude beside a token prints nothing" {
  run_hook_envelope "$(write_envelope /tmp/notes.md "see the claude docs about ${FLAG}")"
  assert_no_decision 'prose Write envelope'
}

@test "a Write envelope of a Python file that launches claude with a token prints a deny" {
  assert_main_prints deny "$(write_envelope /tmp/launch.py \
    "import subprocess
subprocess.run([\"claude\", \"-p\", \"hi\", \"${FLAG}\"])")"
}

@test "a settings file that sets another mode is silent" {
  assert_silent_file /tmp/p/.claude/settings.json \
    '{"permissions":{"defaultMode":"acceptEdits"}}'
  assert_silent_file /tmp/p/.claude/settings.json \
    '{"permissions":{"disableBypassPermissionsMode":"disable"}}'
}

@test "a file that is no settings file and sets a mode with no launch shape is silent" {
  assert_silent_file /tmp/p/package.json "{\"defaultMode\":\"${MODE}\"}"
}

@test "an empty command and an empty write are silent" {
  assert_silent ''
  assert_silent_file /tmp/empty.txt ''
}
