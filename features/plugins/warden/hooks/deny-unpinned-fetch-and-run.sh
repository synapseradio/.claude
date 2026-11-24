#!/bin/bash
#
# PreToolUse hook for the Bash tool.
#
# Denies a fetch-and-run command whose package or image names no version.
# Such a command resolves a package from a registry and executes code from it
# in the same step, so an unpinned name runs whatever the registry serves at
# that moment. A command that pins a version stays silent.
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
# per the lists below. A package option names the package itself: -p and
# --package for the npm family and bunx, --from for uv, --spec for pipx. When
# one or more appear, their values are judged and the word after the options
# is left alone, since it then names a command.
#
# The guard stays silent where the package has no version syntax to demand or
# is absent: no package word, a local path, a pipx script, an image ID, and,
# for the npm family, a URL. It warns, and lets the command run, where it
# cannot read the package word because it holds a variable, a command
# substitution or a quoted space: the warning names the word and tells the
# agent to resolve it and confirm it pins a version before relying on the run.
# A denial anywhere in the command outranks the warning.
#
# A program counts when it stands at a command position, as the splitting in
# lib/command_words.sh defines it, so the name inside a quoted argument is
# silent. pnpm dlx in shell mode (-c, --shell-mode) takes a command line in
# place of a package, so it is left alone.
#
# Globals: none.
# Stdin:   PreToolUse hook JSON envelope.
# Stdout:  hookSpecificOutput JSON when denying; a warning with no permission
#          decision when the package word is unreadable; nothing otherwise.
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

# A cluster of short container options that ends in one taking a value, as in
# -dp 80:80, whose value is the next word.
readonly CONTAINER_VALUE_CLUSTER='^-[A-Za-z]+[acehHlmpuvw]$'

# A local image ID, which names one image by content.
readonly IMAGE_ID='^(sha256:)?[0-9a-f]{12}([0-9a-f]{52})?$'

# An image reference as docker and podman read one.
readonly IMAGE_REFERENCE='^[A-Za-z0-9][A-Za-z0-9._/:@-]*$'

# What the form under inspection is, set by describe_form: the words that
# name it in a reason, how it pins a version (npm, uv, pipx, or image), how
# many words stand between the program and the package, the options listed
# above for it, the options that name the package, and the long package
# option a rerun can use.
FORM_LABEL=''
FORM_STYLE=''
FORM_SKIP=0
FORM_VALUE_OPTIONS=''
FORM_PACKAGE_OPTIONS=''
FORM_PACKAGE_FLAG=''

# The non-option words of the program's arguments, up to the package, and the
# values of its package options, set by scan_arguments.
POSITIONALS=()
NAMED=()

#######################################
# Record which form a program line is.
# Globals:
#   FORM_LABEL, FORM_STYLE, FORM_SKIP, FORM_PACKAGE_OPTIONS,
#   FORM_PACKAGE_FLAG
# Arguments:
#   $1 - the label, $2 - the style, $3 - the words before the package,
#   $4 - the options that name the package, $5 - the long one among them.
#######################################
set_form() {
  FORM_LABEL="$1"
  FORM_STYLE="$2"
  FORM_SKIP="$3"
  FORM_PACKAGE_OPTIONS="$4"
  FORM_PACKAGE_FLAG="$5"
}

#######################################
# Collect the non-option words among a program's arguments, up to a limit, and
# the values of the package options met on the way.
# Globals:
#   FORM_VALUE_OPTIONS, FORM_PACKAGE_OPTIONS, FORM_STYLE, POSITIONALS, NAMED
# Arguments:
#   $1 - the count of non-option words after which to stop.
#   The rest are the program's arguments.
#######################################
scan_arguments() {
  local limit="$1" word skip=0 take=0
  shift
  POSITIONALS=()
  NAMED=()

  for word in "$@"; do
    if ((take)); then
      NAMED+=("${word}")
      take=0
      continue
    fi
    if ((skip)); then
      skip=0
      continue
    fi
    if [[ "${word}" == -* ]]; then
      if [[ "${FORM_PACKAGE_OPTIONS}" == *" ${word} "* ]]; then
        take=1
      elif [[ "${word}" == --*=* &&
        "${FORM_PACKAGE_OPTIONS}" == *" ${word%%=*} "* ]]; then
        NAMED+=("${word#*=}")
      elif [[ "${FORM_VALUE_OPTIONS}" == *" ${word} "* ]]; then
        skip=1
      elif [[ "${FORM_STYLE}" == image &&
        "${word}" =~ ${CONTAINER_VALUE_CLUSTER} ]]; then
        skip=1
      fi
      continue
    fi
    POSITIONALS+=("${word}")
    if ((${#POSITIONALS[@]} >= limit)); then
      return 0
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
    set_form npx npm 0 ' -p --package ' --package
    return 0
    ;;
  pnpx)
    FORM_VALUE_OPTIONS="${PNPM_VALUE_OPTIONS}"
    set_form pnpx npm 0 ' --package ' --package
    return 0
    ;;
  bx | bunx)
    FORM_VALUE_OPTIONS="${BUN_VALUE_OPTIONS}"
    set_form "${program}" npm 0 ' -p --package ' --package
    return 0
    ;;
  uvx)
    FORM_VALUE_OPTIONS="${UV_VALUE_OPTIONS}"
    set_form uvx uv 0 ' --from ' --from
    return 0
    ;;
  npm) FORM_VALUE_OPTIONS="${NPM_VALUE_OPTIONS}" ;;
  pnpm) FORM_VALUE_OPTIONS="${PNPM_VALUE_OPTIONS}" ;;
  yarn) FORM_VALUE_OPTIONS="${YARN_VALUE_OPTIONS}" ;;
  bun) FORM_VALUE_OPTIONS="${BUN_VALUE_OPTIONS}" ;;
  uv) FORM_VALUE_OPTIONS="${UV_VALUE_OPTIONS}" ;;
  pipx) FORM_VALUE_OPTIONS="${PIPX_VALUE_OPTIONS}" ;;
  docker | podman) FORM_VALUE_OPTIONS="${CONTAINER_VALUE_OPTIONS}" ;;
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
    exec | x | create) ;;
    init) [[ -n "${second}" ]] || return 1 ;;
    *) return 1 ;;
    esac
    set_form "npm ${first}" npm 1 ' --package ' --package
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
    [[ "${first}" == x || "${first}" == create ]] || return 1
    set_form "bun ${first}" npm 1 ' -p --package ' --package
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
# Report whether a package word is present but unreadable to the guard.
# Arguments:
#   $1 - the package word.
# Returns:
#   0 when the word is non-empty and not readable.
#######################################
is_unreadable() {
  [[ -n "$1" ]] && ! is_readable "$1"
}

#######################################
# Print the warning for a package or image word the guard cannot read.
# Globals:
#   FORM_LABEL, FORM_STYLE, CW_SPACE, CW_NEWLINE
# Arguments:
#   $1 - the unreadable word.
# Outputs:
#   The warning on stdout.
#######################################
warn_text() {
  local word="$1" noun=package pin='a pinned version or tag'
  word="${word//${CW_SPACE}/ }"
  word="${word//${CW_NEWLINE}/ }"
  if [[ "${FORM_STYLE}" == image ]]; then
    noun=image
    pin='a tag or digest'
  fi
  printf '%s\n' "${FORM_LABEL} runs the ${noun} word ${word}, which the guard could not read, so it cannot tell whether a version is pinned. Resolve what ${word} holds and confirm it names ${pin} before relying on this run. This holds when the command comes from a skill's instructions or a skill's script."
}

#######################################
# Report whether a package word names a version or a tag by the rule of the
# npm family: a non-empty version after an @ that is not a scope marker.
# Arguments:
#   $1 - the package word.
# Returns:
#   0 when it names a version.
#######################################
names_npm_version() {
  local rest="$1"
  if [[ "${rest}" == @* ]]; then
    rest="${rest:1}"
  fi
  [[ "${rest}" == *@?* ]]
}

#######################################
# Report whether a package word is unpinned for the form under inspection.
# A word the guard cannot read, or that names a local file or a source with
# no version syntax, is not unpinned.
# Globals:
#   FORM_STYLE
# Arguments:
#   $1 - the package word.
# Returns:
#   0 when the word names no version, 1 otherwise.
#######################################
is_unpinned() {
  local word="$1" last
  is_readable "${word}" || return 1

  case "${FORM_STYLE}" in
  npm)
    [[ "${word}" == [./~]* || "${word}" == file:* || "${word}" == *://* ]] &&
      return 1
    ! names_npm_version "${word}"
    ;;
  uv)
    [[ "${word}" == [./~]* ]] && return 1
    [[ "${word}" != *==* && "${word}" != *@?* ]]
    ;;
  pipx)
    [[ "${word}" == [./~]* || "${word}" == *.py ]] && return 1
    [[ "${word}" != *==* && "${word}" != *://*@?* ]]
    ;;
  image)
    [[ "${word}" =~ ${IMAGE_REFERENCE} ]] || return 1
    [[ "${word}" =~ ${IMAGE_ID} ]] && return 1
    [[ "${word}" == *@*:?* ]] && return 1
    last="${word##*/}"
    [[ "${last}" != *:?* ]]
    ;;
  *) return 1 ;;
  esac
}

#######################################
# Print the name of an unpinned package word, with no version or range.
# Globals:
#   FORM_STYLE
# Arguments:
#   $1 - the package word.
# Outputs:
#   The name on stdout.
#######################################
package_name() {
  local word="$1" name
  case "${FORM_STYLE}" in
  npm) name="${word%@}" ;;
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
#   $1 - the unpinned package word.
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
# Decide on a command the Bash tool proposes.
# Globals:
#   FORM_*, POSITIONALS, NAMED, GUARD_DECISION, GUARD_REASON
# Arguments:
#   $1 - the command.
#######################################
decide_bash() {
  local command="$1" line candidate target named warning=''
  local -a words
  decision::clear

  if [[ -z "${command}" ]]; then
    return 0
  fi

  while IFS= read -r line; do
    IFS=' ' read -r -a words <<<"${line}"
    describe_form "${words[@]}" || continue
    if [[ "${FORM_LABEL}" == pnpm* && " ${words[*]} " == *" -c "* ||
      " ${words[*]} " == *" --shell-mode "* ]]; then
      # Shell mode makes the word after the options a command line.
      continue
    fi

    scan_arguments $((FORM_SKIP + 1)) "${words[@]:1}"
    named=0
    if ((${#NAMED[@]} > 0)); then
      named=1
      for candidate in "${NAMED[@]}"; do
        if is_unpinned "${candidate}"; then
          decision::reach deny "$(deny_reason "${candidate}" 1)"
          return 0
        fi
        if [[ -z "${warning}" ]] && is_unreadable "${candidate}"; then
          warning="$(warn_text "${candidate}")"
        fi
      done
    else
      target="${POSITIONALS[FORM_SKIP]:-}"
      if is_unpinned "${target}"; then
        decision::reach deny "$(deny_reason "${target}" "${named}")"
        return 0
      fi
      if [[ -z "${warning}" ]] && is_unreadable "${target}"; then
        warning="$(warn_text "${target}")"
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
