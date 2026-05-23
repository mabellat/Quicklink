# QuickLink — developer task runner
#
# Usage:
#   make <target>
#
# Run `make help` to see all available commands.

# ---- Config ------------------------------------------------------------------

BACKEND_DIR := backend
APP_MODULE  := app.main:app
HOST        ?= 127.0.0.1
PORT        ?= 8000

# Prefer `uv run` so commands work without manually activating the venv.
UV   := uv
RUN  := $(UV) run --project $(BACKEND_DIR)

.DEFAULT_GOAL := help
.PHONY: help install sync dev run start prod health test lint format clean

# ---- Meta --------------------------------------------------------------------

help: ## Show this help message
	@echo "QuickLink — available commands:"
	@echo ""
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo ""
	@echo "Override host/port:  make dev HOST=0.0.0.0 PORT=8080"

# ---- Dependencies ------------------------------------------------------------

install: ## Install backend dependencies via uv
	cd $(BACKEND_DIR) && $(UV) sync

sync: install ## Alias for `install`

# ---- Run the backend ---------------------------------------------------------

dev: ## Run backend with auto-reload (development)
	$(RUN) uvicorn $(APP_MODULE) --reload --host $(HOST) --port $(PORT)

run: dev ## Alias for `dev`

start: ## Run backend without auto-reload
	$(RUN) uvicorn $(APP_MODULE) --host $(HOST) --port $(PORT)

prod: ## Run backend with multiple workers (production-style, no reload)
	$(RUN) uvicorn $(APP_MODULE) --host 0.0.0.0 --port $(PORT) --workers 4

# ---- Utilities ---------------------------------------------------------------

health: ## Curl the /health endpoint
	curl -fsS http://$(HOST):$(PORT)/health && echo

test: ## Run backend tests with pytest
	$(RUN) pytest $(BACKEND_DIR)/tests

clean: ## Remove Python caches
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -prune -exec rm -rf {} +
