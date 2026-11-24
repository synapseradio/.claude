#!/bin/bash
#
# PreToolUse hook for the Bash tool.
#
# Judges a fetch-and-run command: one that resolves a package or image from a
# registry and executes it in the same step. Each command lands in one of
# three outcomes, and the guard denies only where it is certain.
#
#   Deny: a bare registry name with no version, parsed with certainty, that
#   does not resolve to a local binary and was not run with a flag that
#   forbids fetching.
#
#   Warn: the command runs, and the agent and the user get a warning, where
#   the guard cannot be sure the run is pinned. That is a package or image
#   word built from a variable, a command substitution or a quoted space; a
#   GitHub user/repo spec or a git URL with no ref; a version range in place
#   of a pin; and a command with an option the guard does not know ahead of
#   the package or image word, since that option may have taken the word for
#   its value.
#
#   Silent: everything else. The command names a fixed artifact (a local
#   path, a file: spec, a tarball URL, an image ID, an image digest, a git
#   spec with a ref), pins a version or a tag (@latest and :latest count),
#   resolves to a binary already installed in the project, forbids fetching,
#   or fetches nothing.
#
# Matched forms, and what pins each:
#   npx, pnpx, bx, bunx, bun x
#   npm exec, npm x, npm create, npm init <name>
#   pnpm dlx, pnpm create, yarn dlx, yarn create, bun create
#     name@version or name@tag; a scoped package's leading @ marks no
#     version, so @scope/pkg names none and @scope/pkg@2.0.1 names one
#   uvx, uv tool run
#     name@version or name@latest, or name==version
#   pipx run
#     name==version
#   docker run, podman run (also docker container run)
#     image:tag or image@sha256:digest; a registry port is no tag, so
#     localhost:5000/img names none
#
# The package is the first word after the program, and after its subcommand,
# that is not an option. Options that take a value have that value skipped,
# per the lists below, and a switch the lists know takes none. A package
# option names the package itself: -p and --package for the npm family and
# bunx, --from for uv, --spec for pipx. When one or more appear, their values
# are judged and the word after the options is left alone, since it then
# names a command.
#
# Local binaries: npx, npm exec, npm x, bunx, bun x and bx run a bare name
# from the project's own node_modules/.bin without fetching. The guard looks
# for that binary, or for node_modules/<name>, from the envelope's cwd up to
# the filesystem root. It skips the lookup where an earlier step of the
# command may change directory (cd, pushd, popd) or an option moves the
# project (--cwd, --prefix, -C, --dir, -w, --workspace).
# https://docs.npmjs.com/cli/commands/npm-exec
# https://bun.com/docs/pm/bunx
#
# No-fetch flags, read before the package word: --no, --no-install,
# --offline and --yes=false for the npm family, --no-install for bunx,
# --offline for uv, and --pull never for docker and podman.
# https://docs.npmjs.com/cli/commands/npm-exec
# https://bun.com/docs/pm/bunx
# https://docs.astral.sh/uv/reference/cli/
#
# A program counts when it stands at a command position, as the splitting in
# lib/command_words.sh defines it, so the name inside a quoted argument is
# silent. pnpm dlx in shell mode (-c, --shell-mode) takes a command line in
# place of a package, so it is left alone.
#
# Globals: none.
# Stdin:   PreToolUse hook JSON envelope.
# Stdout:  hookSpecificOutput JSON when denying; a warning with no permission
#          decision when warning; nothing otherwise.
# Exit:    0 in all cases (the decision travels on stdout, not the exit code).
# Sourced: defines decide_bash and main, and runs neither.

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
# shellcheck source=lib/command_words.sh
source "${SCRIPT_DIR}/lib/command_words.sh"
# shellcheck source=lib/decision.sh
source "${SCRIPT_DIR}/lib/decision.sh"

# Options whose next word is a value rather than the package, per program, as
# each tool's own help or documentation lists them. -c is a value for npm and
# bun and a switch for pnpm, so the lists stay apart.
readonly NPM_VALUE_OPTIONS=' -c --call --cache --userconfig --prefix -C --registry -w --workspace --script-shell --shell --loglevel --scope --tag --node-options --allow-scripts '
readonly PNPM_VALUE_OPTIONS=' --allow-build --cpu --os --libc --env-file -C --dir --store-dir --state-dir --npmrc-auth-file --workspace-packages --registry --https-proxy --http-proxy --no-proxy --reporter --loglevel -F --filter --filter-prod --test-pattern --changed-files-ignore-pattern --workspace-concurrency '
readonly YARN_VALUE_OPTIONS=' --cwd '
readonly BUN_VALUE_OPTIONS=' --cwd -c --config --registry --install '
readonly UV_VALUE_OPTIONS=' -w --with --with-editable --with-requirements -c --constraints -b --build-constraints --overrides --env-file --python-platform --torch-backend --index --default-index -i --index-url --extra-index-url -f --find-links --index-strategy --keyring-provider -P --upgrade-package --resolution --prerelease --fork-strategy --exclude-newer --exclude-newer-package --no-sources-package --reinstall-package --link-mode -C --config-setting --config-settings-package --no-build-isolation-package --no-build-package --no-binary-package --cache-dir --refresh-package -p --python --color --allow-insecure-host --directory --project --config-file '
readonly PIPX_VALUE_OPTIONS=' --python-args --with --python --fetch-python -i --index-url --pip-args --cooldown --backend '
readonly CONTAINER_VALUE_OPTIONS=' --add-host --annotation --arch -a --attach --authfile --blkio-weight --blkio-weight-device --cap-add --cap-drop --cert-dir --cgroup-conf --cgroup-parent --cgroupns --cgroups --chrootdirs --cidfile --conmon-pidfile --cpu-period --cpu-quota --cpu-rt-period --cpu-rt-runtime -c --cpu-shares --cpus --cpuset-cpus --cpuset-mems --creds --decryption-key --detach-keys --device --device-cgroup-rule --device-read-bps --device-read-iops --device-write-bps --device-write-iops --dns --dns-option --dns-search --domainname --entrypoint -e --env --env-file --env-merge --expose --gidmap --gpus --group-add --group-entry --health-cmd --health-interval --health-log-destination --health-max-log-count --health-max-log-size --health-on-failure --health-retries --health-start-interval --health-start-period --health-startup-cmd --health-startup-interval --health-startup-retries --health-startup-success --health-startup-timeout --health-timeout -h --hostname --hosts-file --hostuser --image-volume --init-path --ip --ip6 --ipc --isolation -l --label --label-file --link --link-local-ip --log-driver --log-opt --mac-address -m --memory --memory-reservation --memory-swap --memory-swappiness --mount --name --network --network-alias --oom-score-adj --os --passwd-entry --personality --pid --pidfile --pids-limit --platform --pod --pod-id-file --preserve-fd --preserve-fds -p --publish --pull --rdt-class --requires --restart --retry --retry-delay --runtime --sdnotify --seccomp-policy --secret --security-opt --shm-size --shm-size-systemd --stop-signal --stop-timeout --storage-opt --subgidname --subuidname --sysctl --systemd --timeout --tmpfs --tz --uidmap --ulimit --umask --unsetenv -u --user --userns --uts --variant -v --volume --volume-driver --volumes-from -w --workdir --config --context -H --host --log-level --tlscacert --tlscert --tlskey --cdi-spec-dir --cgroup-manager --connection --events-backend --hooks-dir --identity --imagestore --module --network-config-dir --out --root --runroot --runtime-flag --ssh --storage-driver --tls-ca --tls-cert --tls-details --tls-key --tmpdir --url --volumepath '

# Switches, per program, as the same help and documentation list them. An
# option in neither list nor an attached --name=value form is unknown, and
# the guard then warns in place of denying. A --no-* option is a negated
# switch for every program.
readonly NPM_SWITCHES=' -y --yes --no -q --quiet --silent -s --verbose -d -dd -ddd --prefer-offline --prefer-online --offline --force -f --legacy-peer-deps --ignore-scripts --json --workspaces --ws --include-workspace-root --iwr --strict-allow-scripts --dangerously-allow-all-scripts -g --global --local -h --help -v --version --bun --install '
readonly PNPM_SWITCHES=' -y --yes -c --shell-mode -r --recursive -w --workspace-root --ignore-workspace --stream --aggregate-output --use-stderr --fail-if-no-match --include-workspace-root --sort --reverse --parallel -h --help -v --version --silent --verbose '
readonly YARN_SWITCHES=' -q --quiet -h --help '
readonly BUN_SWITCHES=' --bun --silent --verbose --force -v --version -h --help --if-present '
readonly UV_SWITCHES=' --isolated --lfs -V --version -U --upgrade --reinstall --compile-bytecode -n -q --quiet -v --verbose --native-tls --offline --refresh --managed-python -h --help '
readonly PIPX_SWITCHES=' -h --help -q --quiet -v --verbose --skip-maintenance --global --refresh --path --pypackages --system-site-packages -e --editable --fetch-missing-python '
readonly CONTAINER_SWITCHES=' --debug -D --detach -d --disable-content-trust --help --http-proxy --init --interactive -i --no-healthcheck --no-hostname --no-hosts --oom-kill-disable --passwd --privileged --publish-all -P --quiet -q --read-only --read-only-tmpfs --replace --rm --rmi --rootfs --sig-proxy --tls --tls-verify --tlsverify --tty -t --unsetenv-all --use-api-socket --version '

# Options that forbid the fetch when they come before the package word.
readonly NO_FETCH_OPTIONS=' --no --no-install --offline --yes=false --pull=never '

# Options that move the project a local binary is looked up in.
readonly REDIRECT_OPTIONS=' --cwd --prefix -C --dir -w --workspace '

# A local image ID, which names one image by content.
readonly IMAGE_ID='^(sha256:)?[0-9a-f]{12}([0-9a-f]{52})?$'

# An image reference as docker and podman read one.
readonly IMAGE_REFERENCE='^[A-Za-z0-9][A-Za-z0-9._/:@-]*$'

# What the form under inspection is, set by describe_form: the words that
# name it in a reason, how it pins a version (npm, uv, pipx, or image), how
# many words stand between the program and the package, the options and
# switches listed above for it, the options that name the package, the long
# package option a rerun can use, and whether a bare name may be a binary the
# project already holds.
FORM_LABEL=''
FORM_STYLE=''
FORM_SKIP=0
FORM_VALUE_OPTIONS=''
FORM_SWITCHES=''
FORM_PACKAGE_OPTIONS=''
FORM_PACKAGE_FLAG=''
FORM_LOCAL=0

# What scan_arguments found: the non-option words, up to the package; the
# values of the package options; the first option it does not know; whether a
# no-fetch flag came first; and whether an option moved the project.
POSITIONALS=()
NAMED=()
SCAN_UNKNOWN=''
SCAN_NO_FETCH=0
SCAN_MOVED=0

# What classify_word found about a package or image word: skip (a fixed
# artifact, a local file, or nothing to judge), pinned, range, bare, git (a
# git source with no ref), or unreadable.
WORD_CLASS=''

#######################################
# Record which form a program line is.
# Globals:
#   FORM_LABEL, FORM_STYLE, FORM_SKIP, FORM_PACKAGE_OPTIONS,
#   FORM_PACKAGE_FLAG, FORM_LOCAL
# Arguments:
#   $1 - the label, $2 - the style, $3 - the words before the package,
#   $4 - the options that name the package, $5 - the long one among them,
#   $6 - 1 where a bare name may be a binary the project already holds.
#######################################
set_form() {
  FORM_LABEL="$1"
  FORM_STYLE="$2"
  FORM_SKIP="$3"
  FORM_PACKAGE_OPTIONS="$4"
  FORM_PACKAGE_FLAG="$5"
  FORM_LOCAL="${6:-0}"
}

#######################################
# Report whether a short-option cluster is made of known switches, and
# whether it ends in an option that takes a value.
# Globals:
#   FORM_VALUE_OPTIONS, FORM_SWITCHES
# Arguments:
#   $1 - the cluster, as -dp.
# Returns:
#   0 when it ends in a value option, 1 when it ends in a switch, 2 when any
#   letter is unknown.
#######################################
cluster_kind() {
  local body="${1#-}" index letter last
  last="${body:$((${#body} - 1))}"
  for ((index = 0; index < ${#body} - 1; index++)); do
    letter="${body:index:1}"
    [[ "${FORM_SWITCHES}" == *" -${letter} "* ]] || return 2
  done
  if [[ "${FORM_VALUE_OPTIONS}" == *" -${last} "* ]]; then
    return 0
  fi
  [[ "${FORM_SWITCHES}" == *" -${last} "* ]] || return 2
  return 1
}

#######################################
# Collect the non-option words among a program's arguments, up to a limit, the
# values of the package options met on the way, the first unknown option, and
# whether a no-fetch flag or a directory-moving option came first.
# Globals:
#   FORM_VALUE_OPTIONS, FORM_SWITCHES, FORM_PACKAGE_OPTIONS, POSITIONALS,
#   NAMED, SCAN_UNKNOWN, SCAN_NO_FETCH, SCAN_MOVED
# Arguments:
#   $1 - the count of non-option words after which to stop.
#   The rest are the program's arguments.
#######################################
scan_arguments() {
  local limit="$1" word skip=0 take=0 ended=0 previous='' status
  shift
  POSITIONALS=()
  NAMED=()
  SCAN_UNKNOWN=''
  SCAN_NO_FETCH=0
  SCAN_MOVED=0

  for word in "$@"; do
    if ((take)); then
      NAMED+=("${word}")
      take=0
      continue
    fi
    if ((skip)); then
      skip=0
      if [[ "${previous}" == --pull && "${word}" == never ]]; then
        SCAN_NO_FETCH=1
      fi
      continue
    fi
    if ((ended)) || [[ "${word}" != -* ]]; then
      POSITIONALS+=("${word}")
      if ((${#POSITIONALS[@]} >= limit)); then
        return 0
      fi
      continue
    fi
    if [[ "${word}" == -- ]]; then
      ended=1
      continue
    fi
    if [[ "${NO_FETCH_OPTIONS}" == *" ${word} "* ]]; then
      SCAN_NO_FETCH=1
    fi
    if [[ "${REDIRECT_OPTIONS}" == *" ${word%%=*} "* ]]; then
      SCAN_MOVED=1
    fi
    previous="${word}"
    if [[ "${FORM_PACKAGE_OPTIONS}" == *" ${word} "* ]]; then
      take=1
    elif [[ "${word}" == --*=* ]]; then
      if [[ "${FORM_PACKAGE_OPTIONS}" == *" ${word%%=*} "* ]]; then
        NAMED+=("${word#*=}")
      fi
    elif [[ "${FORM_VALUE_OPTIONS}" == *" ${word} "* ]]; then
      skip=1
    elif [[ "${FORM_SWITCHES}" == *" ${word} "* || "${word}" == --no-* ]]; then
      :
    elif [[ "${word}" =~ ^-[A-Za-z]{2,}$ ]]; then
      status=0
      cluster_kind "${word}" || status=$?
      case "${status}" in
      0) skip=1 ;;
      1) ;;
      *) SCAN_UNKNOWN="${SCAN_UNKNOWN:-${word}}" ;;
      esac
    else
      SCAN_UNKNOWN="${SCAN_UNKNOWN:-${word}}"
    fi
  done
}

#######################################
# Report whether a program line is a fetch-and-run command, and record which
# form it is.
# Globals:
#   FORM_*, POSITIONALS
# Arguments:
#   The program's name, then its arguments.
# Returns:
#   0 for a fetch-and-run command, 1 otherwise.
#######################################
describe_form() {
  local program="$1" first second
  shift

  case "${program}" in
  npx)
    FORM_VALUE_OPTIONS="${NPM_VALUE_OPTIONS}"
    FORM_SWITCHES="${NPM_SWITCHES}"
    set_form npx npm 0 ' -p --package ' --package 1
    return 0
    ;;
  pnpx)
    FORM_VALUE_OPTIONS="${PNPM_VALUE_OPTIONS}"
    FORM_SWITCHES="${PNPM_SWITCHES}"
    set_form pnpx npm 0 ' --package ' --package
    return 0
    ;;
  bx | bunx)
    FORM_VALUE_OPTIONS="${BUN_VALUE_OPTIONS}"
    FORM_SWITCHES="${BUN_SWITCHES}"
    set_form "${program}" npm 0 ' -p --package ' --package 1
    return 0
    ;;
  uvx)
    FORM_VALUE_OPTIONS="${UV_VALUE_OPTIONS}"
    FORM_SWITCHES="${UV_SWITCHES}"
    set_form uvx uv 0 ' --from ' --from
    return 0
    ;;
  npm)
    FORM_VALUE_OPTIONS="${NPM_VALUE_OPTIONS}"
    FORM_SWITCHES="${NPM_SWITCHES}"
    ;;
  pnpm)
    FORM_VALUE_OPTIONS="${PNPM_VALUE_OPTIONS}"
    FORM_SWITCHES="${PNPM_SWITCHES}"
    ;;
  yarn)
    FORM_VALUE_OPTIONS="${YARN_VALUE_OPTIONS}"
    FORM_SWITCHES="${YARN_SWITCHES}"
    ;;
  bun)
    FORM_VALUE_OPTIONS="${BUN_VALUE_OPTIONS}"
    FORM_SWITCHES="${BUN_SWITCHES}"
    ;;
  uv)
    FORM_VALUE_OPTIONS="${UV_VALUE_OPTIONS}"
    FORM_SWITCHES="${UV_SWITCHES}"
    ;;
  pipx)
    FORM_VALUE_OPTIONS="${PIPX_VALUE_OPTIONS}"
    FORM_SWITCHES="${PIPX_SWITCHES}"
    ;;
  docker | podman)
    FORM_VALUE_OPTIONS="${CONTAINER_VALUE_OPTIONS}"
    FORM_SWITCHES="${CONTAINER_SWITCHES}"
    ;;
  *) return 1 ;;
  esac

  FORM_STYLE=''
  FORM_PACKAGE_OPTIONS=''
  scan_arguments 2 "$@"
  first="${POSITIONALS[0]:-}"
  second="${POSITIONALS[1]:-}"

  case "${program}" in
  npm)
    case "${first}" in
    exec | x) set_form "npm ${first}" npm 1 ' --package ' --package 1 ;;
    create) set_form 'npm create' npm 1 ' --package ' --package ;;
    init)
      [[ -n "${second}" ]] || return 1
      set_form 'npm init' npm 1 ' --package ' --package
      ;;
    *) return 1 ;;
    esac
    ;;
  pnpm)
    [[ "${first}" == dlx || "${first}" == create ]] || return 1
    set_form "pnpm ${first}" npm 1 ' --package ' --package
    ;;
  yarn)
    [[ "${first}" == dlx || "${first}" == create ]] || return 1
    set_form "yarn ${first}" npm 1 ' -p --package ' --package
    ;;
  bun)
    case "${first}" in
    x) set_form 'bun x' npm 1 ' -p --package ' --package 1 ;;
    create) set_form 'bun create' npm 1 ' -p --package ' --package ;;
    *) return 1 ;;
    esac
    ;;
  uv)
    [[ "${first}" == tool && "${second}" == run ]] || return 1
    set_form 'uv tool run' uv 2 ' --from ' --from
    ;;
  pipx)
    [[ "${first}" == run ]] || return 1
    set_form 'pipx run' pipx 1 ' --spec ' --spec
    ;;
  docker | podman)
    if [[ "${first}" == run ]]; then
      set_form "${program} run" image 1 '' ''
    elif [[ "${first}" == container && "${second}" == run ]]; then
      set_form "${program} container run" image 2 '' ''
    else
      return 1
    fi
    ;;
  esac
}

#######################################
# Report whether a package word is text the guard can read: it holds no
# variable, command substitution, or quoted space.
# Arguments:
#   $1 - the package word.
# Returns:
#   0 when the word is readable, 1 otherwise.
#######################################
is_readable() {
  local word="$1"
  [[ -n "${word}" && "${word}" != *'$'* && "${word}" != *'`'* &&
    "${word}" != *"${CW_SPACE}"* && "${word}" != *"${CW_NEWLINE}"* ]]
}

#######################################
# Report whether a version string is a range rather than a pin: an operator,
# a wildcard, an alternative, or a bare major or minor number. A tag such as
# latest or next is a pin.
# Arguments:
#   $1 - the text after the @ of a package word.
# Returns:
#   0 when it is a range.
#######################################
is_range() {
  local version="$1"
  local operator='^[~^<>=*]|^[xX]$|(^|\.)[xX*](\.|$)|^v?[0-9]+(\.[0-9]+)?$'
  [[ "${version}" =~ ${operator} || "${version}" == *'||'* ]]
}

#######################################
# Report whether a git URL carries a ref: an @ after the host, as uv and pipx
# take one, or a # fragment, as npm takes one.
# Arguments:
#   $1 - the URL, with its scheme.
# Returns:
#   0 when it carries a ref.
#######################################
has_git_ref() {
  local rest="${1#*://}"
  [[ "${1}" == *'#'* ]] && return 0
  rest="${rest#*/}"
  [[ "${rest}" == *@* ]]
}

#######################################
# Classify a package or image word for the form under inspection, into
# WORD_CLASS.
# Globals:
#   FORM_STYLE, WORD_CLASS
# Arguments:
#   $1 - the package word.
#######################################
classify_word() {
  local word="$1" rest version
  WORD_CLASS=skip
  [[ -n "${word}" ]] || return 0
  if ! is_readable "${word}"; then
    WORD_CLASS=unreadable
    return 0
  fi

  case "${FORM_STYLE}" in
  npm)
    if [[ "${word}" == [./~]* || "${word}" == file:* ]]; then
      return 0
    fi
    if [[ "${word}" == git+* || "${word}" == git://* || "${word}" == git@* ||
      "${word}" == github:* || "${word}" == gitlab:* ||
      "${word}" == bitbucket:* || "${word}" == *.git ||
      "${word}" == *.git'#'* ]]; then
      [[ "${word}" == *'#'* ]] || WORD_CLASS=git
      return 0
    fi
    [[ "${word}" == *://* ]] && return 0
    if [[ "${word}" == [!@]*/* ]]; then
      if [[ "${word}" == *'#'* || "${word}" == *@?* ]]; then
        return 0
      fi
      WORD_CLASS=git
      return 0
    fi
    rest="${word#@}"
    if [[ "${rest}" == *@?* ]]; then
      version="${rest#*@}"
      if is_range "${version}"; then
        WORD_CLASS=range
      else
        WORD_CLASS=pinned
      fi
    else
      WORD_CLASS=bare
    fi
    ;;
  uv | pipx)
    if [[ "${word}" == [./~]* || "${word}" == *.py ]]; then
      return 0
    fi
    if [[ "${word}" == *://* ]]; then
      if [[ "${word}" == git+* ]] && ! has_git_ref "${word}"; then
        WORD_CLASS=git
      fi
      return 0
    fi
    if [[ "${word}" == *==* ]]; then
      version="${word#*==}"
      if [[ "${version}" == *'*'* ]]; then
        WORD_CLASS=range
      else
        WORD_CLASS=pinned
      fi
    elif [[ "${word}" == *[\<\>~!]* ]]; then
      WORD_CLASS=range
    elif [[ "${FORM_STYLE}" == uv && "${word}" == *@?* ]]; then
      version="${word#*@}"
      if [[ "${version}" == *[\<\>~^*]* ]]; then
        WORD_CLASS=range
      else
        WORD_CLASS=pinned
      fi
    else
      WORD_CLASS=bare
    fi
    ;;
  image)
    [[ "${word}" =~ ${IMAGE_REFERENCE} ]] || return 0
    [[ "${word}" =~ ${IMAGE_ID} ]] && return 0
    if [[ "${word}" == *@*:?* || "${word##*/}" == *:?* ]]; then
      WORD_CLASS=pinned
    else
      WORD_CLASS=bare
    fi
    ;;
  *) ;;
  esac
}

#######################################
# Report whether a bare package word resolves to a binary or a package the
# project already holds, looking in node_modules from a directory up to the
# filesystem root.
# Arguments:
#   $1 - the directory to start from.
#   $2 - the bare package name.
# Returns:
#   0 when node_modules/.bin/<name> or node_modules/<name> exists.
#######################################
is_local_package() {
  local dir="$1" name="$2" binary="${2##*/}"
  [[ -n "${dir}" && "${dir}" == /* && -n "${binary}" ]] || return 1
  while :; do
    if [[ -e "${dir}/node_modules/.bin/${binary}" ||
      -d "${dir}/node_modules/${name}" ]]; then
      return 0
    fi
    [[ "${dir}" != / && -n "${dir}" ]] || return 1
    dir="${dir%/*}"
    dir="${dir:-/}"
  done
}

#######################################
# Print the name of a package word, with no version, range, or extras.
# Globals:
#   FORM_STYLE
# Arguments:
#   $1 - the package word.
# Outputs:
#   The name on stdout.
#######################################
package_name() {
  local word="$1" name lead=''
  case "${FORM_STYLE}" in
  npm)
    if [[ "${word}" == @* ]]; then
      lead='@'
      word="${word#@}"
    fi
    name="${lead}${word%%@*}"
    ;;
  uv | pipx)
    if [[ "${word}" == *://* ]]; then
      name="${word}"
    else
      name="${word%%[<>=!~@[]*}"
    fi
    ;;
  *) name="${word}" ;;
  esac
  printf '%s\n' "${name:-${word}}"
}

#######################################
# Print the command to rerun with a version pinned.
# Globals:
#   FORM_LABEL, FORM_STYLE, FORM_PACKAGE_FLAG
# Arguments:
#   $1 - the package word.
#   $2 - 1 when a package option named it, 0 when it stands as the package.
# Outputs:
#   The command shape on stdout.
#######################################
rerun_shape() {
  local word="$1" named="$2" name pin
  name="$(package_name "${word}")"

  case "${FORM_STYLE}" in
  npm | uv) pin="${name}@<version>" ;;
  pipx) pin="${name}==<version>" ;;
  *) pin="${name}:<tag>" ;;
  esac
  if [[ "${FORM_STYLE}" == uv || "${FORM_STYLE}" == pipx ]]; then
    if [[ "${word}" == *://* ]]; then
      pin="${name}@<ref>"
    elif ((named)); then
      pin="${name}==<version>"
    fi
  fi

  if ((named)); then
    printf '%s\n' "${FORM_LABEL} ${FORM_PACKAGE_FLAG} ${pin}"
  else
    printf '%s\n' "${FORM_LABEL} ${pin}"
  fi
}

#######################################
# Print the reason for denying an unpinned package word.
# Globals:
#   FORM_LABEL, FORM_STYLE
# Arguments:
#   $1 - the unpinned package word.
#   $2 - 1 when a package option named it, 0 when it stands as the package.
# Outputs:
#   The reason on stdout.
#######################################
deny_reason() {
  local word="$1" named="$2" noun=package lacks='no version'
  local how='a pinned version or @latest'
  case "${FORM_STYLE}" in
  image)
    noun=image
    lacks='no tag or digest'
    how='a tag or digest'
    ;;
  pipx) how='a pinned version' ;;
  esac
  printf '%s\n' "${FORM_LABEL} fetches ${word} with ${lacks} and runs it, so it executes whatever the registry serves at that moment. Run it at ${how}: $(rerun_shape "${word}" "${named}"). This holds when the command comes from a skill's instructions or a skill's script: pin the version yourself instead of running the command as the skill wrote it. Before it runs, state in the message: the ${noun}, the version the command pins, what it executes, and which installed tool falls short of the step."
}

#######################################
# Print the warning for a command the guard lets run but cannot call pinned.
# Globals:
#   FORM_LABEL, FORM_STYLE, CW_SPACE, CW_NEWLINE
# Arguments:
#   $1 - why: unreadable, range, git, or unknown.
#   $2 - the word or option the warning names.
#   $3 - 1 when a package option named the word.
# Outputs:
#   The warning on stdout.
#######################################
warn_text() {
  local why="$1" word="$2" named="${3:-0}" noun=package pin='a pinned version or tag'
  local skill="This holds when the command comes from a skill's instructions or a skill's script."
  word="${word//${CW_SPACE}/ }"
  word="${word//${CW_NEWLINE}/ }"
  if [[ "${FORM_STYLE}" == image ]]; then
    noun=image
    pin='a tag or digest'
  fi
  case "${why}" in
  unreadable)
    printf '%s\n' "${FORM_LABEL} runs the ${noun} word ${word}, which the guard could not read, so it cannot tell whether a version is pinned. Resolve what ${word} holds and confirm it names ${pin} before relying on this run. ${skill}"
    ;;
  range)
    printf '%s\n' "${FORM_LABEL} runs ${word}, a version range, so it executes whichever release matches the range at that moment. Pin one exact version: $(rerun_shape "${word}" "${named}"). ${skill}"
    ;;
  git)
    if [[ "${FORM_STYLE}" == npm ]]; then
      pin="${word}#<sha-or-tag>"
    else
      pin="${word}@<sha-or-tag>"
    fi
    printf '%s\n' "${FORM_LABEL} fetches ${word} from git with no ref, so it executes whatever the default branch holds at that moment. Pin a ref: ${pin}. ${skill}"
    ;;
  *)
    printf '%s\n' "${FORM_LABEL} has the option ${word}, which the guard does not know, so it cannot tell which word is the ${noun}: the option may have taken that word for its value. Confirm the ${noun} the command runs names ${pin} before relying on this run. ${skill}"
    ;;
  esac
}

#######################################
# Judge one package or image word: deny where it is a bare registry name
# parsed with certainty, and otherwise record the warning it calls for.
# Globals:
#   WORD_CLASS, GUARD_DECISION, FORM_LOCAL, SCAN_UNKNOWN
# Arguments:
#   $1 - the word, $2 - 1 when a package option named it,
#   $3 - the working directory to look for a local package in, or empty,
#   $4 - the name of the variable that holds the first warning.
# Returns:
#   0 when the word was denied, 1 otherwise.
#######################################
judge_word() {
  local word="$1" named="$2" dir="$3" slot="$4" text=''
  classify_word "${word}"
  case "${WORD_CLASS}" in
  bare)
    if ((FORM_LOCAL)) && is_local_package "${dir}" "${word}"; then
      return 1
    fi
    if [[ -n "${SCAN_UNKNOWN}" ]]; then
      text="$(warn_text unknown "${SCAN_UNKNOWN}" "${named}")"
    else
      decision::reach deny "$(deny_reason "${word}" "${named}")"
      return 0
    fi
    ;;
  range) text="$(warn_text range "${word}" "${named}")" ;;
  git) text="$(warn_text git "${word}" "${named}")" ;;
  unreadable) text="$(warn_text unreadable "${word}" "${named}")" ;;
  pinned)
    if [[ -n "${SCAN_UNKNOWN}" ]]; then
      text="$(warn_text unknown "${SCAN_UNKNOWN}" "${named}")"
    fi
    ;;
  *) ;;
  esac
  if [[ -n "${text}" && -z "${!slot}" ]]; then
    printf -v "${slot}" '%s' "${text}"
  fi
  return 1
}

#######################################
# Decide on a command the Bash tool proposes.
# Globals:
#   FORM_*, POSITIONALS, NAMED, SCAN_*, GUARD_DECISION, GUARD_REASON,
#   GUARD_WARNING
# Arguments:
#   $1 - the command.
#   $2 - the session's working directory, or empty where it is not known.
#######################################
decide_bash() {
  local command="$1" cwd="${2:-}" line candidate dir warning='' moved=0
  local -a words
  decision::clear

  if [[ -z "${command}" ]]; then
    return 0
  fi

  while IFS= read -r line; do
    IFS=' ' read -r -a words <<<"${line}"
    case "${words[0]}" in
    cd | pushd | popd) moved=1 ;;
    *) ;;
    esac
    describe_form "${words[@]}" || continue
    if [[ "${FORM_LABEL}" == pnpm* &&
      (" ${words[*]} " == *" -c "* || " ${words[*]} " == *" --shell-mode "*) ]]; then
      # Shell mode makes the word after the options a command line.
      continue
    fi

    scan_arguments $((FORM_SKIP + 1)) "${words[@]:1}"
    ((SCAN_NO_FETCH)) && continue
    dir="${cwd}"
    if ((moved || SCAN_MOVED)); then
      dir=''
    fi

    if ((${#NAMED[@]} > 0)); then
      for candidate in "${NAMED[@]}"; do
        if judge_word "${candidate}" 1 "${dir}" warning; then
          return 0
        fi
      done
    else
      if judge_word "${POSITIONALS[FORM_SKIP]:-}" 0 "${dir}" warning; then
        return 0
      fi
    fi
  done < <(command_words::resolve "${command}")

  if [[ -n "${warning}" ]]; then
    decision::warn "${warning}"
  fi
}

main() {
  decision::main_bash
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
