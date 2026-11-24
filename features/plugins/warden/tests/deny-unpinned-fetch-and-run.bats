#!/usr/bin/env bats
#
# Tests for deny-unpinned-fetch-and-run.sh, the PreToolUse Bash hook that
# denies a command which resolves a package or image from a registry and runs
# it, where the command names no version.
#
# The denial cases cover each fetch-and-run form with its package unpinned,
# the options that name the package, the options docker and podman take
# values for, and each command position the match may sit at. The silent
# cases cover each form pinned, the neighbors of each form that run nothing
# fetched, words the guard cannot read, and form names inside text.

# Single quotes are intentional throughout: the guard has to receive the
# literal text, never its expansion (SC2016).
# shellcheck disable=SC2016

setup_file() {
  export BATS_TEST_TIMEOUT=10
}

setup() {
  load "${BATS_TEST_DIRNAME}/hook-helper.bash"
  load_guard deny-unpinned-fetch-and-run
  isolate_home
}

@test "each package-runner form is denied when its package names no version" {
  local -a forms=(
    'npx cowsay hello'
    'npx @scope/pkg'
    'npx cowsay@ hello'
    'npm exec cowsay -- hello'
    'npm x cowsay hello'
    'npm create vite my-app'
    'npm init vite my-app'
    'npm init --yes vite'
    'npm --prefix ./app exec cowsay'
    'pnpm dlx cowsay hello'
    'pnpx cowsay hello'
    'pnpm create vite my-app'
    'yarn dlx cowsay hello'
    'yarn create vite my-app'
    'bun create vite my-app'
    'bunx cowsay hello world'
    'bunx @scope/pkg'
    'bunx --bun cowsay'
    'bunx --cwd ./app cowsay'
    'bun x cowsay'
    'bun --bun x cowsay'
    'bx cowsay hello'
    'uvx ruff check .'
    'uvx --python 3.12 ruff check .'
    'uvx --with requests ruff check .'
    'uv --directory app tool run ruff check .'
    'uv tool run ruff check .'
    'pipx run cowsay hello'
    'docker run --rm alpine echo hi'
    'docker container run --rm alpine echo hi'
    'podman run --rm alpine echo hi'
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies "${form}"
  done
}

@test "each package-runner form stays silent when its package pins a version" {
  local -a forms=(
    'npx cowsay@1.6.0 hello'
    'npx cowsay@latest hello'
    'npx @scope/pkg@2.0.1'
    'npm exec cowsay@1.6.0 -- hello'
    'npm x cowsay@1.6.0 hello'
    'npm create vite@5.4.0 my-app'
    'npm init vite@5.4.0 my-app'
    'npm init --yes vite@5.4.0'
    'npm --prefix ./app exec cowsay@1.6.0'
    'pnpm dlx cowsay@1.6.0 hello'
    'pnpx cowsay@1.6.0 hello'
    'pnpm create vite@5.4.0 my-app'
    'yarn dlx cowsay@1.6.0 hello'
    'yarn create vite@5.4.0 my-app'
    'bun create vite@5.4.0 my-app'
    'bunx cowsay@1.5.0 lolcatjs'
    'bunx @scope/pkg@latest hello'
    'bunx --bun --silent cowsay@1.5.0 hello'
    'bunx --cwd ./app cowsay@1.5.0'
    'bun x cowsay@1.5.0'
    'bx cowsay@1.6.0 hello'
    'uvx ruff@0.8.0 check .'
    'uvx ruff@latest check .'
    'uvx ruff==0.8.0 check .'
    'uvx --python 3.12 ruff@0.8.0 check .'
    'uv tool run ruff@0.8.0 check .'
    'pipx run cowsay==6.0 hello'
    'docker run --rm alpine:3.20 echo hi'
    'docker run --rm alpine@sha256:0123456789abcdef echo hi'
    'docker container run --rm alpine:3.20 echo hi'
    'podman run --rm alpine:3.20 echo hi'
    'docker run --rm registry.example.com:5000/team/img:v2'
  )
  local form
  for form in "${forms[@]}"; do
    assert_silent "${form}"
  done
}

@test "a package option names the package, and the word after the options is left alone" {
  local -a unpinned=(
    'npx -p typescript tsc --version'
    'npx --package typescript tsc'
    'npx --package=typescript tsc'
    'npm exec --package typescript -- tsc'
    'bunx -p typescript tsc@5.0.0'
    'bunx --package=typescript tsc'
    'bunx -p typescript@5.6.2 -p cowsay tsc'
    'pnpm dlx --package typescript tsc'
    'yarn dlx -p typescript tsc'
    'uvx --from ruff ruff check .'
    'uvx --from=ruff ruff check .'
    'uv tool run --from ruff ruff check .'
    'pipx run --spec esptool esptool.py'
  )
  local -a pinned=(
    'npx -p typescript@5.6.2 tsc --version'
    'npx --package=typescript@5.6.2 tsc'
    'npm exec --package typescript@5.6.2 -- tsc'
    'bunx --package typescript@5.6.2 tsc --version'
    'bunx -p @scope/pkg@2.0.1 bin'
    'pnpm dlx --package typescript@5.6.2 tsc'
    'yarn dlx -p typescript@5.6.2 tsc'
    'uvx --from ruff==0.8.0 ruff check .'
    'uvx --from git+https://github.com/httpie/cli@3.2.4 httpie'
    'uv tool run --from ruff==0.8.0 ruff check .'
    'pipx run --spec esptool==4.6.2 esptool.py'
  )
  local form
  for form in "${unpinned[@]}"; do
    assert_denies "${form}"
  done
  for form in "${pinned[@]}"; do
    assert_silent "${form}"
  done
}

@test "a docker or podman option value is never read as the image" {
  local -a unpinned=(
    'docker run -v /data:/data alpine'
    'docker run -p 80:80 alpine'
    'docker run -dp 80:80 alpine'
    'docker run -p 80:80 -e FOO=bar --name web alpine'
    'docker run -it --entrypoint /bin/sh alpine'
    'docker run --mount type=bind,src=/a,dst=/b alpine'
    'docker run --platform linux/amd64 alpine'
    'docker run --network host --env-file .env alpine'
    'docker run -u 1000:1000 -w /app -h box alpine'
    'docker -H tcp://host:2375 run alpine'
    'docker --context staging run alpine'
    'podman run --pull always --tz UTC alpine'
    'podman run --secret token --userns keep-id alpine'
    'podman --connection remote run alpine'
  )
  local -a pinned=(
    'docker run -v /data:/data alpine:3.20'
    'docker run -p 80:80 alpine:3.20'
    'docker run -dp 80:80 alpine:3.20'
    'docker run -p 80:80 -e FOO=bar --name web alpine:3.20'
    'docker run -it --entrypoint /bin/sh alpine:3.20'
    'docker run --mount type=bind,src=/a,dst=/b alpine:3.20'
    'docker run --platform linux/amd64 alpine:3.20'
    'docker run --network host --env-file .env alpine:3.20'
    'docker run -u 1000:1000 -w /app -h box alpine:3.20'
    'docker -H tcp://host:2375 run alpine:3.20'
    'docker --context staging run alpine:3.20'
    'podman run --pull always --tz UTC alpine:3.20'
    'podman run --secret token --userns keep-id alpine:3.20'
    'podman --connection remote run alpine:3.20'
  )
  local form
  for form in "${unpinned[@]}"; do
    assert_denies "${form}"
  done
  for form in "${pinned[@]}"; do
    assert_silent "${form}"
  done
}

@test "a registry port is not a tag" {
  assert_denies 'docker run localhost:5000/img'
  assert_silent 'docker run localhost:5000/img:1.2'
}

@test "an unpinned package runner is denied at each command position and behind each wrapper word" {
  local -a forms=(
    'cd app && npx cowsay hello'
    'git status; uvx ruff check .'
    'echo hi | npx cowsay'
    $'cd app\nnpm exec cowsay'
    '(cd app && pnpm dlx cowsay)'
    'echo "$(npx cowsay hi)"'
    'sudo docker run --rm alpine'
    'env CI=1 npx cowsay'
    'exec npx cowsay'
    'command npx cowsay'
    'echo hi | xargs npx cowsay'
    'cd app && bunx cowsay hello | cat'
    'bunx cowsay@1.5.0 && bunx lolcatjs'
    '${DOTTY_LOCAL_PREFIX:-/usr/local}/bin/bunx cowsay'
    "bash -c 'cd app && npx cowsay'"
  )
  local form
  for form in "${forms[@]}"; do
    assert_denies "${form}"
  done
}

@test "a denial names the package and the command to rerun with" {
  local -a cases=(
    'npx cowsay hello|npx cowsay@<version>'
    'bunx @scope/pkg|bunx @scope/pkg@<version>'
    'npx -p typescript tsc|npx --package typescript@<version>'
    'uvx ruff check .|uvx ruff@<version>'
    'uvx --from ruff ruff|uvx --from ruff==<version>'
    'pipx run cowsay hello|pipx run cowsay==<version>'
    'docker run --rm alpine|docker run alpine:<tag>'
  )
  local entry
  for entry in "${cases[@]}"; do
    run_bash_hook "${entry%%|*}"
    assert_decision 'deny' "${entry%%|*}"
    assert_reason_contains "${entry#*|}"
  done
}

@test "the neighbors of each form that run nothing fetched stay silent" {
  local -a forms=(
    'bunx --version'
    'bunx'
    'npm init -y'
    'npm init'
    'npm install cowsay'
    'npm run exec'
    'npx -c "echo hi"'
    'bun run create'
    'bun run x'
    'bun install'
    'bun add cowsay'
    'pnpm install'
    'yarn add cowsay'
    'uv run pytest'
    'uv tool install ruff'
    'pipx install cowsay'
    'docker ps -a'
    'docker build -t app .'
    'docker rm run'
    'docker run'
    'docker run --rm'
    'podman images'
  )
  local form
  for form in "${forms[@]}"; do
    assert_silent "${form}"
  done
}

@test "an image or package word built from a variable runs with a warning that names it" {
  assert_warns 'docker run $IMAGE' '$IMAGE'
  assert_warns 'docker run --rm "${REGISTRY}/app" ls' '${REGISTRY}/app'
  assert_warns 'npx "$PKG" hello' '$PKG'
  assert_warns 'uvx --from "$SPEC" tool' '$SPEC'
  assert_warns 'cd app && podman run $IMAGE' '$IMAGE'
}

@test "a denial anywhere in the command outranks a variable-word warning" {
  assert_denies 'docker run $IMAGE && npx cowsay'
  assert_denies 'npx cowsay && docker run $IMAGE'
  assert_denies 'npx -p "$PKG" -p typescript tsc'
}

@test "a pinned command with a variable argument after the package stays silent" {
  assert_silent 'docker run alpine:3.20 echo $HOME'
  assert_silent 'npx cowsay@1.6.0 "$MESSAGE"'
}

@test "an envelope proposing a variable image prints a warning with no permission decision" {
  run_hook_envelope '{"tool_name":"Bash","tool_input":{"command":"docker run $IMAGE"}}'
  assert_warning_output '$IMAGE' 'docker run $IMAGE'
}

@test "a local path, an image ID, or a URL stays silent" {
  local -a forms=(
    'docker run 0123456789ab'
    'docker run -v ./data:/data'
    'npx ./tools/cli.js'
    'npx https://example.com/tool-1.0.0.tgz'
    'bunx ./bin/tool'
    'uvx --from ./local-pkg tool'
    'pipx run script.py'
    'pipx run --path ./tool'
    "pnpm dlx -c 'cowsay hello'"
  )
  local form
  for form in "${forms[@]}"; do
    assert_silent "${form}"
  done
}

@test "a version range in place of a pin runs with a warning, for npm, uv, and pipx" {
  assert_warns 'npx cowsay@^1.0.0 hello' 'cowsay@^1.0.0'
  assert_warns 'npx cowsay@~1.2.0' 'cowsay@~1.2.0'
  assert_warns 'npx cowsay@>=1' 'cowsay@>=1'
  assert_warns 'npx cowsay@1' 'cowsay@1'
  assert_warns 'npx cowsay@1.2' 'cowsay@1.2'
  assert_warns 'npx cowsay@1.x' 'cowsay@1.x'
  assert_warns 'npx cowsay@*' 'cowsay@*'
  assert_warns 'npx @scope/pkg@^2.0.0' '@scope/pkg@^2.0.0'
  assert_warns 'pnpm dlx cowsay@^1.0.0' 'cowsay@^1.0.0'
  assert_warns 'bunx cowsay@^1.0.0' 'cowsay@^1.0.0'
  assert_warns 'uvx ruff>=0.8' 'ruff>=0.8'
  assert_warns 'uvx ruff==0.8.*' 'ruff==0.8.*'
  assert_warns 'uvx --from ruff~=0.8.0 ruff' 'ruff~=0.8.0'
  assert_warns 'pipx run cowsay>=6' 'cowsay>=6'
}

@test "a tag or an exact version stays silent, a prerelease included" {
  assert_silent 'npx cowsay@latest'
  assert_silent 'npx cowsay@next'
  assert_silent 'npx cowsay@1.2.3-beta.1'
  assert_silent 'uvx ruff@1.2.3'
  assert_silent 'docker run alpine:latest'
}

@test "a git or GitHub source with no ref runs with a warning, and with a ref stays silent" {
  assert_warns 'npx user/repo' 'user/repo'
  assert_warns 'npm init user/repo' 'user/repo'
  assert_warns 'npx github:user/repo' 'github:user/repo'
  assert_warns 'npx git+https://github.com/user/repo.git' 'git+https://github.com/user/repo.git'
  assert_warns 'uvx --from git+https://github.com/user/repo tool' 'git+https://github.com/user/repo'
  assert_warns 'uvx --from git+https://git@github.com/user/repo tool' 'git+https://git@github.com/user/repo'
  assert_warns 'pipx run --spec git+https://github.com/user/repo tool' 'git+https://github.com/user/repo'
  assert_silent 'npx user/repo#abc1234'
  assert_silent 'npx github:user/repo#v1.2.0'
  assert_silent 'npx git+https://github.com/user/repo.git#main'
  assert_silent 'npx user/repo@v1.2.0'
  assert_silent 'uvx --from git+https://github.com/user/repo@v1.2.0 tool'
  assert_silent 'pipx run --spec git+https://github.com/user/repo@abc1234 tool'
}

@test "an option the guard does not know ahead of the package warns in place of denying" {
  assert_warns 'docker run --weird alpine' '--weird'
  assert_warns 'docker run --weird alpine:3.20' '--weird'
  assert_warns 'docker run -itx alpine' '-itx'
  assert_warns 'podman run --weird alpine' '--weird'
  assert_warns 'npx --weird cowsay' '--weird'
  assert_warns 'bunx --weird cowsay' '--weird'
  assert_warns 'uvx --weird ruff' '--weird'
  assert_warns 'pipx run --weird cowsay' '--weird'
}

@test "known switches, attached values, and negated switches never make the guard unsure" {
  assert_denies 'docker run --rm -it --init --privileged alpine'
  assert_denies 'docker run --weird=1 alpine'
  assert_denies 'docker run --no-healthcheck alpine'
  assert_denies 'npx --yes --no-audit cowsay'
  assert_denies 'uvx --isolated --no-cache ruff'
  assert_denies 'docker run -dp 80:80 alpine'
}

@test "a flag that forbids the fetch keeps the command silent" {
  assert_silent 'npx --no cowsay'
  assert_silent 'npx --no-install cowsay'
  assert_silent 'npx --yes=false cowsay'
  assert_silent 'npx --offline cowsay'
  assert_silent 'npm exec --no -- cowsay'
  assert_silent 'bunx --no-install cowsay'
  assert_silent 'uvx --offline ruff'
  assert_silent 'docker run --pull never alpine'
  assert_silent 'podman run --pull=never alpine'
  assert_denies 'docker run --pull always alpine'
  assert_denies 'npx cowsay --no'
}

@test "a bare name that resolves to a local binary is silent, searched from the cwd upward" {
  local project="${BATS_TEST_TMPDIR}/project"
  mkdir -p "${project}/node_modules/.bin" "${project}/node_modules/lodash" \
    "${project}/packages/app/src"
  : >"${project}/node_modules/.bin/cowsay"
  : >"${project}/node_modules/.bin/tool"
  local deep="${project}/packages/app/src"

  assert_silent_in "${project}" 'npx cowsay'
  assert_silent_in "${deep}" 'npx cowsay hello'
  assert_silent_in "${deep}" 'npm exec cowsay'
  assert_silent_in "${deep}" 'npm x cowsay'
  assert_silent_in "${deep}" 'bunx cowsay'
  assert_silent_in "${deep}" 'bun x cowsay'
  assert_silent_in "${deep}" 'bx cowsay'
  assert_silent_in "${deep}" 'npx @scope/tool'
  assert_silent_in "${deep}" 'npx lodash'
  assert_silent_in "${deep}" 'npx -p cowsay cowsay'
  assert_denies_in "${deep}" 'npx not-installed'
  assert_denies_in "${deep}" 'bunx not-installed'
  assert_denies_in "${deep}" 'npm create cowsay'
  assert_denies_in "${deep}" 'pnpm dlx cowsay'
  assert_denies_in "${BATS_TEST_TMPDIR}" 'npx cowsay'
}

@test "the local lookup is skipped where the project may change before the runner" {
  local project="${BATS_TEST_TMPDIR}/project"
  mkdir -p "${project}/node_modules/.bin"
  : >"${project}/node_modules/.bin/cowsay"

  assert_denies_in "${project}" 'cd other && npx cowsay'
  assert_denies_in "${project}" '(cd other && bunx cowsay)'
  assert_denies_in "${project}" 'pushd other; npx cowsay'
  assert_denies_in "${project}" 'npx --prefix other cowsay'
  assert_denies_in "${project}" 'bunx --cwd other cowsay'
  assert_denies_in "${project}" 'npm exec -w pkg cowsay'
}

@test "an envelope carries the cwd that the local lookup reads" {
  local project="${BATS_TEST_TMPDIR}/project"
  mkdir -p "${project}/node_modules/.bin"
  : >"${project}/node_modules/.bin/cowsay"
  run_hook_envelope "$(jq -nc --arg d "${project}" \
    '{tool_name:"Bash",cwd:$d,tool_input:{command:"npx cowsay"}}')"
  assert_no_decision 'npx cowsay in a project that holds it'
  run_hook_envelope "$(jq -nc --arg d "${BATS_TEST_TMPDIR}" \
    '{tool_name:"Bash",cwd:$d,tool_input:{command:"npx cowsay"}}')"
  assert_decision deny 'npx cowsay outside it'
}

@test "a form named inside text, as an argument, or as part of a longer word stays silent" {
  local -a forms=(
    'echo "npx cowsay hello"'
    'echo bunx'
    'grep -rn npx scripts/'
    'git commit -m "docs: explain docker run"'
    'git commit -m "docs: explain bun x cowsay"'
    'mynpx cowsay'
    'mybunx cowsay'
    'cat docs/npx.md'
    ''
  )
  local form
  for form in "${forms[@]}"; do
    assert_silent "${form}"
  done
}

@test "an envelope proposing an unpinned npx prints a PreToolUse denial" {
  assert_main_prints deny \
    '{"tool_name":"Bash","tool_input":{"command":"npx cowsay hi"}}'
}
