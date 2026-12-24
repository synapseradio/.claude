#!/usr/bin/env bats
#
# Tests for deny-costly-rm.py, the PreToolUse Bash guard that refuses a
# recursive rm by what it targets. Each case hands the guard command text to
# judge; none runs the rm it describes.

export BATS_TEST_TIMEOUT=10

setup() {
  load "${BATS_TEST_DIRNAME}/hook-helper.bash"
  isolate_home
  export TMPDIR="${BATS_TEST_TMPDIR}/tmpdir/"
  PROJECT="${HOME}/projects/app"
  mkdir -p "${TMPDIR}" "${PROJECT}/src"
}

#######################################
# Run the guard as its own process, on the envelope on stdin.
# Globals:
#   BATS_TEST_DIRNAME, SYSTEM_TEMP_ROOT
#######################################
main() {
  local python=/usr/bin/python3
  [[ -x "${python}" ]] || python=python3
  "${python}" -I -S "${BATS_TEST_DIRNAME}/../hooks/deny-costly-rm.py" \
    "${SYSTEM_TEMP_ROOT:-/tmp}"
}

#######################################
# Hand the guard an envelope proposing a command from a directory.
# Arguments:
#   $1 - the session's working directory.
#   $2 - the shell command.
#######################################
propose_in() {
  local envelope
  envelope="$(jq -nc --arg cwd "$1" --arg command "$2" \
    '{tool_name:"Bash",cwd:$cwd,tool_input:{command:$command}}')" || return 1
  run_hook_envelope "${envelope}"
}

#######################################
# Assert the guard refuses a command run from a directory.
# Arguments:
#   $1 - the session's working directory.
#   $2 - the shell command.
#######################################
assert_refuses_in() {
  propose_in "$1" "$2"
  assert_decision deny "$2"
}

#######################################
# Assert the guard passes a command run from a directory.
# Arguments:
#   $1 - the session's working directory.
#   $2 - the shell command.
#######################################
assert_passes_in() {
  propose_in "$1" "$2"
  assert_no_decision "$2"
}

#######################################
# Stand a directory of this test's own in for /tmp, so that the test's HOME
# lies outside every temp root wherever bats keeps its files.
# Globals:
#   SYSTEM_TEMP_ROOT, BATS_TEST_TMPDIR
#######################################
move_system_temp() {
  SYSTEM_TEMP_ROOT="${BATS_TEST_TMPDIR}/system-tmp"
  mkdir -p "${SYSTEM_TEMP_ROOT}"
}

#######################################
# Assert the guard denies each command on stdin, one per line, run
# from the project.
#######################################
assert_each_denied() {
  local form
  local -a forms=()
  while IFS= read -r form; do
    forms+=("${form}")
  done
  ((${#forms[@]} > 0)) || return 1
  for form in "${forms[@]}"; do
    assert_refuses_in "${PROJECT}" "${form}"
  done
}

#######################################
# Assert the guard stays silent about each command on stdin, one per line, run
# from the project.
#######################################
assert_each_silent() {
  local form
  local -a forms=()
  while IFS= read -r form; do
    forms+=("${form}")
  done
  ((${#forms[@]} > 0)) || return 1
  for form in "${forms[@]}"; do
    assert_passes_in "${PROJECT}" "${form}"
  done
}

@test "a recursive rm of the disk root or a folder directly inside it or /private is refused" {
  assert_each_denied <<'EOF'
rm -rf /
rm -r /usr
rm -R /usr/
rm --recursive //usr//.
rm -f -r -- /etc
rm -rf /private/var
rm -rf /usr/local/..
rm -rf /tmp/x/../..
rm -rf /*
rm -rf /{usr,etc}
EOF
}

@test "a recursive rm of the home directory or a folder directly inside it is refused in each spelling" {
  assert_each_denied <<'EOF'
rm -rf ~
rm -rf ~/Documents
rm -rf "$HOME"
rm -rf "${HOME}/Documents"
rm -rf $HOME/*
rm -rf ~/.c*
rm -rf ~/{Documents,Music}
rm -rf ../../projects
cd ~ && rm -rf Documents
cd ~; rm -rf *
EOF
  assert_refuses_in "${PROJECT}" "rm -rf ${HOME}"
  assert_refuses_in "${PROJECT}" "rm -rf ${HOME}/Documents/"
}

@test "a home directory reached through a symlinked parent is refused" {
  ln -s "${HOME}" "${BATS_TEST_TMPDIR}/link"
  assert_refuses_in "${PROJECT}" "rm -rf ${BATS_TEST_TMPDIR}/link/"
  assert_refuses_in "${PROJECT}" "rm -rf ${BATS_TEST_TMPDIR}/link/Documents"
}

@test "a recursive rm of a repository or worktree root is refused, and of a folder inside it passes" {
  move_system_temp
  mkdir "${PROJECT}/.git" "${HOME}/projects/tree"
  printf 'gitdir: elsewhere\n' >"${HOME}/projects/tree/.git"
  assert_each_denied <<'EOF'
rm -rf .
rm -rf ~/projects/app
rm -rf ../app/
cd src && rm -rf ..
rm -rf ../tree
EOF
  assert_each_silent <<'EOF'
rm -rf src
rm -rf ./src/*
EOF
}

@test "beneath a temp root a linked worktree is refused and a clone passes" {
  mkdir -p "${TMPDIR}/clone/.git" "${TMPDIR}/tree"
  printf 'gitdir: elsewhere\n' >"${TMPDIR}/tree/.git"
  assert_each_denied <<'EOF'
rm -rf "$TMPDIR/tree"
EOF
  assert_each_silent <<'EOF'
rm -rf "$TMPDIR/clone"
EOF
}

@test "a whole temp root, or a wildcard directly under one, is refused" {
  assert_each_denied <<'EOF'
rm -rf /tmp
rm -rf /private/tmp/
rm -rf "$TMPDIR"
rm -rf "${TMPDIR:-/tmp}"
rm -rf /tmp/*
rm -rf /private/tmp/build-*
rm -rf "${TMPDIR%/}"/build-*
cd /tmp && rm -rf *
EOF
  assert_refuses_in "${PROJECT}" "rm -rf ${TMPDIR%/}"
}

@test "a target the command text leaves unknown is refused" {
  move_system_temp
  assert_each_denied <<'EOF'
rm -rf "$DIR"
rm -rf "${DIR:?}/build"
rm -rf "$1"
rm -rf "$@"
rm -rf "$(git rev-parse --show-toplevel)"
rm -rf `pwd`
rm -rf ~/projects/$NAME
EOF
  assert_refuses_in "${PROJECT}" "rm -rf ${SYSTEM_TEMP_ROOT}/\$NAME"
  assert_refuses_in "${PROJECT}" "rm -rf ${SYSTEM_TEMP_ROOT}/a/\$NAME/../.."
}

@test "a variable the command sets is judged by its literal value, and passes without one" {
  assert_each_denied <<'EOF'
D=~/Documents; rm -rf "$D"
export D=/usr; rm -rf $D
for d in /tmp/ok /usr; do rm -rf "$d"; done
for d in ~/*; do rm -rf "$d"; done
EOF
  assert_each_silent <<'EOF'
D=/usr; D=/tmp/ok; rm -rf "$D"
D="$(mktemp -d)"; rm -rf "$D"
while read -r d; do rm -rf "$d"; done <list
for ((i = 0; i < 3; i++)); do rm -rf "$i"; done
EOF
}

@test "a costly rm is refused at each command position" {
  assert_each_denied <<'EOF'
ls && rm -rf ~
ls || rm -rf ~
ls | rm -rf ~
(rm -rf ~)
echo "$(rm -rf ~)"
if true; then rm -rf ~; fi
case x in a) rm -rf ~ ;; esac
sudo -u root rm -rf ~
\rm -rf ~
rm -rf $'' ~
/bin/rm -rf ~
bash -c 'cd ~ && rm -rf Documents'
rm -rf /tmp/a; rm -rf ~ >/dev/null 2>&1
EOF
  assert_refuses_in "${PROJECT}" $'ls\nrm -rf ~'
  assert_refuses_in "${PROJECT}" $'cat >x <<\'E\'\nit\'s\nE\nrm -rf ~'
}

@test "ordinary cleanup of temp folders passes" {
  assert_each_silent <<'EOF'
rm -rf /private/tmp/trial.2GVNJz/repo
rm -rf /tmp/mirror; git clone -q --shared "$HOME/projects/app" /tmp/mirror
for a in one two; do rm -rf /tmp/plan/t-$a; cp -R /tmp/plan/clone /tmp/plan/t-$a; done
rm -rf /tmp/base.2xDVle "${TMPDIR:-/tmp}/trust.6Gf5p4"
ls; rm -rf /tmp/plan/profile-*
rm -rf /tmp/build-1/part-$n
rm -rf "/tmp/a*"
EOF
}

@test "an rm that is not recursive passes, and so does the text of one" {
  assert_each_silent <<'EOF'
rm ~/notes.txt
rm -f "$FILE"
git rm -r .
echo "rm -rf ~"
ls # rm -rf ~
EOF
  assert_passes_in "${PROJECT}" $'cat >x <<\'E\'\nrm -rf ~\nE'
}

@test "an rm whose folder comes from elsewhere passes" {
  assert_each_silent <<'EOF'
cd "$DIR" && rm -rf Documents
pushd ~; popd; rm -rf Documents
find ~ -name x | xargs rm -rf
find . -name x -exec rm -rf {} +
EOF
  assert_passes_in '' 'rm -rf Documents'
}

@test "a directory change inside a subshell ends with it" {
  assert_each_silent <<'EOF'
(cd ~ && ls); rm -rf src
EOF
}

@test "the refusal names the operand and the folder it reaches" {
  move_system_temp
  mkdir "${PROJECT}/.git"
  assert_refuses_in "${PROJECT}" "rm -rf \"\$HOME/Documents\""
  assert_reason_contains "\$HOME/Documents"
  assert_reason_contains "${HOME}/Documents,"
  assert_refuses_in "${PROJECT}" 'rm -rf .'
  assert_reason_contains 'git worktree remove'
}

@test "a costly rm at the end of a long command is refused in time" {
  local line text=''
  for line in {1..600}; do
    text+="line ${line}: some words (more), and others; perform"$'\n'
  done
  assert_refuses_in "${PROJECT}" "git commit -m \"${text}\"; rm -rf ~"
}

@test "an envelope proposing a costly rm prints a PreToolUse denial" {
  assert_main_prints deny \
    "{\"tool_name\":\"Bash\",\"cwd\":\"${HOME}\",\"tool_input\":{\"command\":\"rm -rf Documents\"}}"
}
