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
    'uvx --from git+https://github.com/httpie/cli httpie'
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
