# =============================================================================
# Frappe SaaS Boilerplate — Makefile
# =============================================================================

.PHONY: help setup build up down logs shell bench create-tenant delete-tenant \
        backup restore migrate test dev clean

# Default target
help: ## Show this help
	@echo "Frappe SaaS Boilerplate"
	@echo "======================"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ---------------------------------------------------------------------------
# Setup & Build
# ---------------------------------------------------------------------------

setup: ## First-time setup: copy env, build, start, create manager site
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env from .env.example — edit it before proceeding."; exit 1; fi
	$(MAKE) build
	$(MAKE) up
	@echo "Waiting for services to be healthy..."
	@sleep 30
	bash scripts/setup-manager-site.sh

build: ## Build custom Docker image with saas_manager baked in
	@export APPS_JSON_BASE64=$$(base64 -w 0 apps.json 2>/dev/null || base64 apps.json | tr -d '\n') && \
	docker compose build \
		--build-arg APPS_JSON_BASE64=$$APPS_JSON_BASE64 \
		--build-arg FRAPPE_VERSION=$${FRAPPE_VERSION:-v16}

# ---------------------------------------------------------------------------
# Docker Compose Operations
# ---------------------------------------------------------------------------

up: ## Start all services
	docker compose up -d

down: ## Stop all services
	docker compose down

logs: ## Tail logs from all services
	docker compose logs -f

shell: ## Open a bash shell in the backend container
	docker compose exec backend bash

bench: ## Run a bench command (usage: make bench CMD="--site all migrate")
	docker compose exec backend bench $(CMD)

# ---------------------------------------------------------------------------
# Development
# ---------------------------------------------------------------------------

dev: ## Start in development mode (with overrides, no Traefik)
	docker compose -f docker-compose.yml -f docker-compose.override.yml up -d

dev-logs: ## Tail logs in development mode
	docker compose -f docker-compose.yml -f docker-compose.override.yml logs -f

# ---------------------------------------------------------------------------
# Tenant Management
# ---------------------------------------------------------------------------

create-tenant: ## Create a new tenant (usage: make create-tenant SUBDOMAIN=acme EMAIL=admin@acme.com PLAN=starter)
	bash scripts/create-tenant.sh $(SUBDOMAIN) $(EMAIL) $(PLAN)

delete-tenant: ## Delete a tenant (usage: make delete-tenant SUBDOMAIN=acme)
	bash scripts/delete-tenant.sh $(SUBDOMAIN)

# ---------------------------------------------------------------------------
# Maintenance
# ---------------------------------------------------------------------------

backup: ## Backup all sites
	bash scripts/backup-all.sh

restore: ## Restore a site (usage: make restore SITE=acme.yoursaas.com BACKUP_PATH=/path/to/backup)
	bash scripts/restore-site.sh $(SITE) $(BACKUP_PATH)

migrate: ## Run migrations on all sites
	bash scripts/migrate-all.sh

# ---------------------------------------------------------------------------
# Testing
# ---------------------------------------------------------------------------

test: ## Run saas_manager tests
	docker compose exec backend bench --site $${MANAGER_SITE:-manage.localhost} run-tests --app saas_manager

# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

clean: ## Remove all containers, volumes, and images (DESTRUCTIVE)
	@echo "WARNING: This will delete all data. Press Ctrl+C to cancel."
	@sleep 5
	docker compose down -v --rmi local
