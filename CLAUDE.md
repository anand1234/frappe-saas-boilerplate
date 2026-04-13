# Frappe Multi-Tenant SaaS Boilerplate

## Architecture Overview

This is a Frappe-based multi-tenant SaaS platform using **site-per-tenant** isolation. Each customer gets their own Frappe site with a separate database, routed via DNS hostname.

### Key Components

- **Management Site** (`manage.yoursaas.com`) — Runs the `saas_manager` app. Handles tenant provisioning, billing, metering, and admin operations.
- **Tenant Sites** (`{subdomain}.yoursaas.com`) — Individual customer sites. They do NOT have `saas_manager` installed — only the apps relevant to their plan.
- **Traefik** — Reverse proxy handling TLS termination and wildcard domain routing.
- **Frappe Nginx** — Internal routing by `Host` header to the correct site.

### How Tenant Provisioning Works

1. User submits signup form → `saas_manager.api.signup.create_tenant` creates a `SaaS Tenant` doc
2. `after_insert` hook fires → `saas_manager.tasks.provisioning.enqueue_site_creation` enqueues a background job
3. Background job (on `long` queue) runs `bench new-site`, installs apps, creates admin user
4. Status updates: Pending → Provisioning → Active (or Failed)
5. Welcome email sent with credentials

### Docker Services

All services defined in `docker-compose.yml`:
- `db` (MariaDB 11.x), `redis-cache`, `redis-queue`
- `configurator` (one-shot setup), `backend`, `frontend` (nginx), `websocket`
- `queue-short`, `queue-long`, `scheduler`
- `traefik` (TLS + routing)

## Project Structure

```
BoilerPlateApp/
├── docker-compose.yml          # Production stack
├── docker-compose.override.yml # Dev overrides
├── Dockerfile                  # Custom image build
├── apps.json                   # Apps to bake into Docker image
├── .env.example                # All configuration vars
├── Makefile                    # Common operations
├── traefik/                    # Traefik config
├── scripts/                    # Operational scripts
│   ├── setup-manager-site.sh   # First-time setup
│   ├── create-tenant.sh        # CLI tenant creation
│   ├── backup-all.sh           # Backup all sites
│   └── ...
├── apps/saas_manager/          # The SaaS management Frappe app
│   └── saas_manager/
│       ├── hooks.py            # Event wiring
│       ├── setup.py            # Install/migrate hooks
│       ├── saas_manager/doctype/
│       │   ├── saas_settings/  # Global SaaS config (singleton)
│       │   ├── subscription_plan/ # Plan definitions
│       │   ├── saas_tenant/    # Tenant records
│       │   ├── billing_event/  # Payment gateway events
│       │   └── tenant_activity_log/ # Usage metrics
│       ├── api/
│       │   ├── signup.py       # Public signup endpoint
│       │   ├── tenant.py       # Tenant management
│       │   └── billing.py      # Stripe/Razorpay webhooks
│       ├── tasks/
│       │   ├── provisioning.py # Site creation background job
│       │   ├── billing.py      # Trial/subscription checks
│       │   ├── metering.py     # Usage metric collection
│       │   └── cleanup.py      # Auto-suspend/delete
│       ├── utils/
│       │   ├── site_operations.py # bench CLI wrappers
│       │   ├── stripe_utils.py
│       │   ├── razorpay_utils.py
│       │   └── auth.py         # API key auth
│       ├── www/                # Public web pages
│       │   ├── signup.*        # Signup form
│       │   ├── pricing.*       # Pricing page
│       │   └── provision_status.* # Provisioning status
│       └── templates/emails/   # Email templates
└── .github/workflows/          # CI/CD
```

## Common Commands

```bash
make setup          # First-time: build + start + create management site
make dev            # Start in dev mode (no Traefik, exposed ports)
make build          # Build Docker image
make up / down      # Start/stop services
make create-tenant SUBDOMAIN=acme EMAIL=admin@acme.com PLAN=starter
make backup         # Backup all sites
make migrate        # Run migrations on all sites
make test           # Run saas_manager tests
make shell          # Shell into backend container
```

## How to Add a New Custom App

1. Develop your app in `apps/your_app/`
2. Add it to `apps.json`
3. Rebuild: `make build`
4. Install on management site: `make bench CMD="--site manage.yoursaas.com install-app your_app"`
5. Add to a plan's `apps_to_install` field: `["your_app"]`
6. New tenants on that plan will auto-install the app

## How to Add a New Payment Gateway

1. Add gateway fields to `SaaS Settings` doctype JSON
2. Create `utils/your_gateway_utils.py` with SDK wrappers
3. Add webhook handler in `api/billing.py`
4. Register webhook URL with gateway: `https://manage.yoursaas.com/api/method/saas_manager.api.billing.your_gateway_webhook`

## How to Add a New Subscription Plan

Via Frappe Desk: SaaS Manager → Subscription Plan → + New
Or via fixtures in `saas_manager/setup.py` → `create_default_plans()`

## Testing

```bash
make test   # Runs bench tests for saas_manager
```

Tests live alongside their DocTypes: `doctype/saas_tenant/test_saas_tenant.py`

## Key Files When Debugging

- `hooks.py` — All event wiring (scheduler, doc_events, routes)
- `tasks/provisioning.py` — Site creation logic
- `utils/site_operations.py` — bench CLI wrappers (where subprocess calls happen)
- Docker logs: `make logs` or `docker compose logs backend`
