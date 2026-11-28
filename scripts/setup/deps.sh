#!/bin/bash
#
# Provision a checkout: bun install, uv sync, and the gauge types. Each
# step runs when the hash of its inputs differs from its stamp or its product
# is missing, and writes its stamp only after it succeeds.

readonly SETUP_GAUGE_TYPES_PATH='features/mods/context-gauge/.claude-plugin/types'

#######################################
# Run one step unless its stamp matches and its product exists.
# Globals:
#   REPO_ROOT
# Arguments:
#   The step name, its product path, the hash of its inputs, then the command.
# Outputs:
#   "skip <step> (inputs unchanged)" or "run <step>".
# Returns:
#   1 where the command fails; the stamp is then left as it was.
#######################################
setup::step() {
  local name="$1" product="$2" hash="$3"
  shift 3
  if [[ -e "${product}" ]] && stamp::matches "${name}" "${hash}"; then
    echo "skip ${name} (inputs unchanged)"
    return 0
  fi
  echo "run ${name}"
  "$@" || return 1
  stamp::write "${name}" "${hash}" || return 1
}

#######################################
# Replace this checkout's gauge types with the primary checkout's copy.
# Globals:
#   PRIMARY_ROOT, SETUP_GAUGE_TYPES_PATH
# Arguments:
#   None
#######################################
setup::copy_gauge_types() {
  local target="${SETUP_GAUGE_TYPES_PATH}"
  rm -rf -- "${target}" || return 1
  mkdir -p -- "${target%/*}" || return 1
  cp -R -- "${PRIMARY_ROOT}/${target}" "${target}" || return 1
}

#######################################
# Lay gauge types from a bundled declarations file as claude-code/index.d.ts.
# The file is copied under a temporary name and renamed, so index.d.ts is never
# a partial copy that the version check would take for current.
# Globals:
#   SETUP_GAUGE_TYPES_PATH
# Arguments:
#   The bundled claude-code.d.ts.
#######################################
setup::lay_gauge_types() {
  local dir="${SETUP_GAUGE_TYPES_PATH}/claude-code"
  mkdir -p -- "${dir}" || return 1
  cp -- "$1" "${dir}/index.d.ts.tmp" || return 1
  mv -- "${dir}/index.d.ts.tmp" "${dir}/index.d.ts" || return 1
}

#######################################
# Read the Claude Code version a declarations file names on its first line,
# "// Written by Claude Code <version>.".
# Globals:
#   SETUP_TYPES_VERSION (set), such as 2.1.332
# Arguments:
#   The file.
# Returns:
#   1 where the first line names no version.
#######################################
setup::types_version() {
  local -r pattern='^// Written by Claude Code ([0-9]+(\.[0-9]+)*)\.$'
  local line=''
  IFS= read -r line <"$1" || [[ -n "${line}" ]] || return 1
  line="${line%$'\r'}"
  [[ "${line}" =~ ${pattern} ]] || return 1
  SETUP_TYPES_VERSION="${BASH_REMATCH[1]}"
}

#######################################
# Whether the first dotted version is higher than the second, compared part by
# part as numbers: 2.1.316 is higher than 2.1.99.
# Arguments:
#   Two versions of numeric parts.
# Returns:
#   0 where the first is higher, 1 otherwise.
#######################################
setup::version_newer() {
  local -a left right
  IFS=. read -r -a left <<<"$1"
  IFS=. read -r -a right <<<"$2"
  local count="${#left[@]}" index first second
  if ((${#right[@]} > count)); then
    count="${#right[@]}"
  fi
  for ((index = 0; index < count; index++)); do
    first=$((10#${left[index]:-0}))
    second=$((10#${right[index]:-0}))
    if ((first > second)); then
      return 0
    fi
    if ((first < second)); then
      return 1
    fi
  done
  return 1
}

#######################################
# Find the newest bundled claude-code.d.ts: the highest version named on the
# first line, and the most recently modified file within that version. Claude
# Code writes one under its per-user temp directory each time its
# plugin-authoring skill loads.
# Globals:
#   SETUP_CLAUDE_TMP_ROOT, the directory holding the claude-* temp directories;
#   HOME/.claude/.tmp where unset
#   SETUP_BUNDLED_TYPES, SETUP_BUNDLED_VERSION (set), the file and its version
#   SETUP_TYPES_VERSION (set)
# Arguments:
#   None
# Returns:
#   1 where no bundled file names a version.
#######################################
setup::newest_bundled_types() {
  local root="${SETUP_CLAUDE_TMP_ROOT:-${HOME}/.claude/.tmp}"
  local best='' best_version='' file
  for file in "${root}"/claude-*/bundled-skills/*/*/plugin-authoring/types/claude-code.d.ts; do
    [[ -f "${file}" ]] || continue
    setup::types_version "${file}" || continue
    if [[ -z "${best}" ]] ||
      { [[ "${file}" -nt "${best}" ]] &&
        ! setup::version_newer "${best_version}" "${SETUP_TYPES_VERSION}"; } ||
      setup::version_newer "${SETUP_TYPES_VERSION}" "${best_version}"; then
      best="${file}"
      best_version="${SETUP_TYPES_VERSION}"
    fi
  done
  [[ -n "${best}" ]] || return 1
  SETUP_BUNDLED_TYPES="${best}"
  SETUP_BUNDLED_VERSION="${best_version}"
}

#######################################
# The primary checkout's gauge types: lay them from the newest bundled
# declarations file unless the types the engine laid there are as new. The laid
# index.d.ts alone says whether types are present.
# Globals:
#   SETUP_GAUGE_TYPES_PATH
# Arguments:
#   None
#######################################
setup::gauge_types_from_bundle() {
  if ! setup::newest_bundled_types; then
    echo "skip gauge-types (no bundled claude-code.d.ts)"
    return 0
  fi
  local engine="${SETUP_GAUGE_TYPES_PATH}/claude-code/index.d.ts"
  if [[ -f "${engine}" ]]; then
    if ! setup::types_version "${engine}" ||
      ! setup::version_newer "${SETUP_BUNDLED_VERSION}" "${SETUP_TYPES_VERSION}"; then
      echo "skip gauge-types (laid types are current)"
      return 0
    fi
  fi
  echo "run gauge-types"
  setup::lay_gauge_types "${SETUP_BUNDLED_TYPES}" || return 1
}

#######################################
# A linked worktree's gauge types: a copy of the primary checkout's.
# Globals:
#   PRIMARY_ROOT, SETUP_GAUGE_TYPES_PATH
# Arguments:
#   None
#######################################
setup::gauge_types_from_primary() {
  local source="${PRIMARY_ROOT}/${SETUP_GAUGE_TYPES_PATH}"
  if [[ ! -d "${source}" ]]; then
    echo "skip gauge-types (no types in the primary checkout)"
    return 0
  fi
  local -a inputs=()
  local file
  while IFS= read -r file; do
    inputs+=("${file}")
  done < <(find "${source}" -type f | LC_ALL=C sort)
  local hash
  hash="$(stamp::hash ${inputs[@]+"${inputs[@]}"})" || return 1
  setup::step gauge-types "${SETUP_GAUGE_TYPES_PATH}" "${hash}" \
    setup::copy_gauge_types || return 1
}

#######################################
# The gauge types step: a linked worktree copies the primary checkout's types,
# and the primary checkout lays its own from the bundled declarations.
# Arguments:
#   None
#######################################
setup::gauge_types() {
  if repo_root::in_linked_worktree; then
    setup::gauge_types_from_primary
  else
    setup::gauge_types_from_bundle
  fi
}

#######################################
# Run every provisioning step, in order.
# Arguments:
#   None
#######################################
setup::deps() {
  local hash
  hash="$(stamp::hash bun.lock package.json)" || return 1
  setup::step bun node_modules/.bin/biome "${hash}" \
    bun install --frozen-lockfile || return 1
  hash="$(stamp::hash uv.lock pyproject.toml)" || return 1
  setup::step uv .venv/bin/python "${hash}" \
    uv sync --frozen || return 1
  setup::gauge_types || return 1
}
