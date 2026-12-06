SHELL := /bin/bash
EVAL_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
CODEX_HOME := $(EVAL_DIR)/.codex-home
MARKETPLACE := $(CODEX_HOME)/marketplaces/operate-eval-plugins
VENV_PYTHON := $(EVAL_DIR)/.venv/bin/python
PLUGIN := operate-studio@operate-eval-plugins
L2_OUTPUT := outputs/l2-results.json
L3_OUTPUT := outputs/l3-results.json

.DEFAULT_GOAL := help
.PHONY: help setup python-deps node-deps env config server server-no-instructions plugin-install test replay smoke-live level-1 level-2 level-3 l1 l2 l3 marketplace-level-1 smoke-marketplace-live audit-marketplace-live

help:
	@echo "Operate.Center — Harness-Aware Plugin Evals (OpenAI Cookbook Pattern)"
	@echo
	@echo "Setup"
	@echo "  make setup                  Install Python/Node deps, write .env and sandboxed Codex config"
	@echo
	@echo "Offline / Free (No API key required)"
	@echo "  make level-1                Deterministic direct tool tests (Level 1 — Studio)"
	@echo "  make marketplace-level-1    Deterministic 18-case Marketplace plugin checks (Level 1)"
	@echo "  make replay                 Re-grade recorded Level 2 & Level 3 traces under data/"
	@echo "  make test                   Run unit tests for grader & fixture logic"
	@echo "  make smoke-live             Read-only smoke check against OPERATE_BASE_URL (/api/mcp/openai)"
	@echo "  make smoke-marketplace-live Read-only smoke check against /api/mcp/openai/marketplace"
	@echo "  make audit-marketplace-live Track B full 28-tool live contract & security audit"
	@echo
	@echo "Live Model Evals (Requires OPENAI_API_KEY in .env + running 'make server')"
	@echo "  make server                 Start local HTTP MCP fixture server WITH initialize.instructions"
	@echo "  make server-no-instructions Start fixture server WITHOUT instructions (reproduces Codex drift)"
	@echo "  make level-2                Standalone Responses API loop via promptfoo (Level 2)"
	@echo "  make level-3                Sandboxed Codex SDK harness via promptfoo (Level 3)"

setup: python-deps node-deps env config
	@echo "Setup complete."
	@set -a && . ./.env && set +a; \
	key="$${OPENAI_API_KEY:-}"; \
	if [ -z "$$key" ] || [ "$$key" = "your-api-key" ]; then \
	  echo "OPENAI_API_KEY is not set in .env (only needed for level-2 and level-3 live runs)."; \
	fi

python-deps:
	uv sync

node-deps:
	npm install

env:
	@if [ ! -f .env ]; then cp .env.example .env; fi
	@awk -v home="$(CODEX_HOME)" -v py="$(VENV_PYTHON)" ' \
	  BEGIN { h = 0; p = 0 } \
	  /^CODEX_HOME=/ { print "CODEX_HOME=" home; h = 1; next } \
	  /^PROMPTFOO_PYTHON=/ { print "PROMPTFOO_PYTHON=" py; p = 1; next } \
	  { print } \
	  END { \
	    if (!h) print "CODEX_HOME=" home; \
	    if (!p) print "PROMPTFOO_PYTHON=" py; \
	  }' .env > .env.tmp && mv .env.tmp .env

config:
	@sed 's|^source = .*|source = "$(MARKETPLACE)"|' \
	  $(CODEX_HOME)/config.toml.example > $(CODEX_HOME)/config.toml

test:
	python3 -m unittest discover -s tests -v

replay:
	python3 replay.py

smoke-live:
	python3 smoke_live.py

smoke-marketplace-live:
	python3 smoke_marketplace_live.py

audit-marketplace-live:
	python3 audit_marketplace_live_contract.py

marketplace-level-1:
	python3 marketplace_level_one.py

server:
	PUBLISH_INSTRUCTIONS=1 uv run server.py

server-no-instructions:
	PUBLISH_INSTRUCTIONS=0 uv run server.py

plugin-install: node-deps env config
	@set -a && . ./.env && set +a && \
	  CODEX_HOME="$(CODEX_HOME)" npx codex plugin add "$(PLUGIN)"

level-1 l1:
	python3 level_one.py

level-2 l2: setup
	@mkdir -p outputs
	@set -a && . ./.env && set +a && \
	  npx promptfoo eval -c promptfooconfig.yaml --no-cache --output $(L2_OUTPUT)

level-3 l3: setup plugin-install
	@mkdir -p outputs
	@set -a && . ./.env && set +a && \
	  npx promptfoo eval -c promptfooconfig.codex.yaml --no-cache --output $(L3_OUTPUT)
