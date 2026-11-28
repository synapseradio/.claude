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
# Clear a staging or aside directory an interrupted run left, and make sure the
# types directory's parent exists.
# Globals:
#   SETUP_GAUGE_TYPES_PATH
# Arguments:
#   None
#######################################
setup::prepare_gauge_staging() {
  local target="${SETUP_GAUGE_TYPES_PATH}"
  mkdir -p -- "${target%/*}" || return 1
  rm -rf -- "${target}.staging" "${target}.old" || return 1
}

#######################################
# Replace the gauge types directory with its staging sibling. The directory is
# absent only between two renames; the mod's tsconfig extends a file inside it,
# and an editor's TypeScript server drops the extended config while it is
# missing.
# Globals:
#   SETUP_GAUGE_TYPES_PATH
# Arguments:
#   None
#######################################
setup::swap_gauge_types() {
  local target="${SETUP_GAUGE_TYPES_PATH}"
  local staging="${target}.staging" aside="${target}.old"
  if [[ -e "${target}" ]]; then
    mv -- "${target}" "${aside}" || return 1
  fi
  mv -- "${staging}" "${target}" || return 1
  rm -rf -- "${aside}" || return 1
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
  setup::prepare_gauge_staging || return 1
  cp -R -- "${PRIMARY_ROOT}/${target}" "${target}.staging" || return 1
  setup::swap_gauge_types
}

#######################################
# Print the tsconfig the mod extends. Its include paths are relative to the
# types directory, since tsc resolves an extended config's include from that
# config's own directory.
# Arguments:
#   None
# Outputs:
#   The tsconfig.json content.
#######################################
setup::gauge_tsconfig() {
  cat <<'EOF'
{
  "compilerOptions": {
    "target": "es2023", "lib": ["es2023"], "types": [],
    "module": "esnext", "moduleResolution": "bundler",
    "strict": true, "noUncheckedIndexedAccess": true,
    "noEmit": true, "skipLibCheck": true,
    "jsx": "react", "jsxFactory": "h", "jsxFragmentFactory": "Fragment"
  },
  "include": [".", "../../hooks", "../../types", "../../tests"]
}
EOF
}

#######################################
# Lay gauge types from a bundled declarations file: the file as
# claude-code/index.d.ts and the tsconfig beside it, swapped in whole.
# Globals:
#   SETUP_GAUGE_TYPES_PATH
# Arguments:
#   The bundled claude-code.d.ts.
#######################################
setup::lay_gauge_types() {
  local staging="${SETUP_GAUGE_TYPES_PATH}.staging"
  setup::prepare_gauge_staging || return 1
  mkdir -p -- "${staging}/claude-code" || return 1
  cp -- "$1" "${staging}/claude-code/index.d.ts" || return 1
  setup::gauge_tsconfig >"${staging}/tsconfig.json" || return 1
  setup::swap_gauge_types
}

#######################################
# Print the Claude Code version a declarations file names on its first line,
# "// Written by Claude Code <version>.".
# Arguments:
#   The file.
# Outputs:
#   The version, such as 2.1.332.
# Returns:
#   1 where the first line names no version.
#######################################
setup::types_version() {
  local -r pattern='^// Written by Claude Code ([0-9]+(\.[0-9]+)*)\.$'
  local line=''
  IFS= read -r line <"$1" || [[ -n "${line}" ]] || return 1
  line="${line%$'\r'}"
  [[ "${line}" =~ ${pattern} ]] || return 1
  printf '%s\n' "${BASH_REMATCH[1]}"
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
# Print the newest bundled claude-code.d.ts: the highest version named on the
# first line, and the most recently modified file within that version. Claude
# Code writes one under its per-user temp directory each time its
# plugin-authoring skill loads.
# Globals:
#   SETUP_CLAUDE_TMP_ROOT, the directory holding the claude-* temp directories;
#   HOME/.claude/.tmp where unset
# Arguments:
#   None
# Outputs:
#   The file's path.
# Returns:
#   1 where no bundled file names a version.
#######################################
setup::newest_bundled_types() {
  local root="${SETUP_CLAUDE_TMP_ROOT:-${HOME}/.claude/.tmp}"
  local best='' best_version='' file version
  for file in "${root}"/claude-*/bundled-skills/*/*/plugin-authoring/types/claude-code.d.ts; do
    [[ -f "${file}" ]] || continue
    version="$(setup::types_version "${file}")" || continue
    if [[ -z "${best}" ]] || setup::version_newer "${version}" "${best_version}"; then
      best="${file}"
      best_version="${version}"
    elif ! setup::version_newer "${best_version}" "${version}" &&
      [[ "${file}" -nt "${best}" ]]; then
      best="${file}"
      best_version="${version}"
    fi
  done
  [[ -n "${best}" ]] || return 1
  printf '%s\n' "${best}"
}

#######################################
# The primary checkout's gauge types: lay them from the newest bundled
# declarations file unless the types the engine laid there are as new.
# Globals:
#   SETUP_GAUGE_TYPES_PATH
# Arguments:
#   None
#######################################
setup::gauge_types_from_bundle() {
  local bundled
  if ! bundled="$(setup::newest_bundled_types)"; then
    echo "skip gauge-types (no bundled claude-code.d.ts)"
    return 0
  fi
  local engine="${SETUP_GAUGE_TYPES_PATH}/claude-code/index.d.ts"
  local have bundled_version
  bundled_version="$(setup::types_version "${bundled}")" || return 1
  if [[ -f "${engine}" && -f "${SETUP_GAUGE_TYPES_PATH}/tsconfig.json" ]]; then
    if ! have="$(setup::types_version "${engine}")" ||
      ! setup::version_newer "${bundled_version}" "${have}"; then
      echo "skip gauge-types (laid types are current)"
      return 0
    fi
  fi
  local hash
  hash="$(stamp::hash "${bundled}")" || return 1
  setup::step gauge-types "${engine}" "${hash}" \
    setup::lay_gauge_types "${bundled}" || return 1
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
