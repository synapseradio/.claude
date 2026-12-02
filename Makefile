# Verification, formatting, provisioning, and rendering for this repository;
# each target names one entry script. Runs under GNU make 3.81.
# Runner flags go in ARGS (make test ARGS="-k name"), since a flag after the
# target belongs to make itself. A literal $ in ARGS is written $$.

.DEFAULT_GOAL := help

.PHONY: help test lint fmt verify suites commit-msg setup tools render \
  render-check project

RUNNER := uv run --frozen python scripts/verify/cli.py

help: ## List every target
	@awk 'BEGIN { FS = ":.*## " } /^[a-z-]+:.*## / { printf "%-13s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

test: ## Run the test suites a scope selects (ARGS)
	@$(RUNNER) test $(ARGS)

lint: ## Run the linters a scope selects, applying their safe fixes (ARGS)
	@$(RUNNER) lint $(ARGS)

fmt: ## Format files through treefmt; no scope formats the whole tree (ARGS)
	@$(RUNNER) fmt $(ARGS)

verify: ## Format, then lint and test in parallel, for one scope (ARGS)
	@$(RUNNER) verify $(ARGS)

suites: ## Print the job manifest as JSON
	@$(RUNNER) list --json

commit-msg: ## Check the commit message file MSG against the Conventional Commits rules
	@test -n "$$MSG" || { echo 'make commit-msg needs MSG=<file>' >&2; exit 2; }
	@"$$HOME/.dotfiles/node_modules/.bin/commitlint" --config "$$HOME/.dotfiles/commitlint.config.mjs" --edit "$$MSG"

setup: ## Provision this worktree: bun install, uv sync, gauge types
	@bash scripts/setup.sh deps

tools: ## Install the Brewfile tools
	@bash scripts/setup.sh tools

render: ## Render the rulesets pool into rulesets/-render
	@bash scripts/render.sh render

render-check: ## Check the rulesets pool and its rendered copy
	@bash scripts/render.sh check

project: ## Run the pi and opencode projections; refused in a linked worktree (ARGS)
	@bash scripts/render.sh project $(ARGS)
