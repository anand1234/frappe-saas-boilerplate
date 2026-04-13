# Frappe SaaS Boilerplate

A production-ready, multi-tenant SaaS platform built on [Frappe Framework](https://frappe.io). Deploy once, sell to many — every custom app you build plugs right in.

## What You Get

- **Site-per-tenant isolation** — Each customer gets their own database and site
- **Tenant provisioning** — Automated site creation via signup form or CLI
- **Subscription billing** — Stripe and Razorpay integration with webhook handlers
- **Usage metering** — Track users, storage, and activity per tenant
- **Lifecycle management** — Auto-suspend expired trials, cleanup abandoned tenants
- **Docker Compose deployment** — Production-ready with Traefik, MariaDB, Redis
- **CI/CD pipelines** — GitHub Actions for building images and running tests

## Prerequisites

- Docker and Docker Compose v2+
- A domain with DNS control (for wildcard subdomain routing)
- Git

## Quick Start

```bash
# Clone the repo
git clone https://github.com/your-org/BoilerPlateApp.git
cd BoilerPlateApp

# Configure
cp .env.example .env
# Edit .env with your domain, passwords, and API keys

# Build and start
make setup
```

This will:
1. Build a custom Docker image with `saas_manager` baked in
2. Start all services (DB, Redis, Frappe, Traefik)
3. Create the management site
4. Seed default subscription plans

## Creating Tenants

**Via Web UI:**
Visit `https://manage.yoursaas.com/signup`

**Via CLI:**
```bash
make create-tenant SUBDOMAIN=acme EMAIL=admin@acme.com PLAN=starter
```

**Via API:**
```bash
curl -X POST https://manage.yoursaas.com/api/method/saas_manager.api.signup.create_tenant \
  -H "Content-Type: application/json" \
  -d '{"tenant_name": "Acme", "subdomain": "acme", "admin_email": "admin@acme.com"}'
```

## Development

```bash
# Start in dev mode (exposed ports, live reload, no Traefik)
make dev

# Access the management site at http://localhost:8080
# Access MariaDB at localhost:3306
```

## Adding Your Custom Apps

This boilerplate is designed as a chassis for your custom Frappe apps:

1. Create your app: `cd apps && bench new-app your_app`
2. Add to `apps.json`
3. Rebuild: `make build`
4. Configure which plans include your app via the Subscription Plan DocType

## Configuration Reference

All configuration is in `.env`. See `.env.example` for documentation of every variable.

Key sections:
- **Database** — MariaDB credentials
- **Redis** — Cache and queue endpoints
- **SaaS Manager** — Base domain, management site, admin password
- **Traefik** — SSL email, dashboard credentials
- **Stripe/Razorpay** — Payment gateway API keys
- **Email** — SMTP configuration

## Operations

| Command | Description |
|---------|-------------|
| `make up` | Start all services |
| `make down` | Stop all services |
| `make logs` | Tail all service logs |
| `make shell` | Shell into backend container |
| `make backup` | Backup all sites |
| `make migrate` | Run migrations on all sites |
| `make test` | Run tests |

## Production Deployment Checklist

- [ ] Set strong passwords in `.env` (DB, admin, encryption key)
- [ ] Configure DNS: `*.yoursaas.com` → your server IP
- [ ] Configure Stripe/Razorpay webhook URLs
- [ ] Set up SMTP for transactional email
- [ ] Add daily backup cron job: `scripts/cron/daily-backup.sh`
- [ ] Configure monitoring for Docker containers
- [ ] Review and customize subscription plans
- [ ] Test the full signup → provisioning → login flow

## Architecture

```
                     ┌──────────┐
    Internet ───────►│ Traefik  │ (TLS + routing)
                     └────┬─────┘
                          │
                     ┌────▼─────┐
                     │  Nginx   │ (routes by Host header)
                     └────┬─────┘
                          │
              ┌───────────┼───────────┐
              │           │           │
         ┌────▼───┐  ┌───▼────┐  ┌──▼──────┐
         │Backend │  │Workers │  │Scheduler│
         │(Frappe)│  │(RQ)    │  │         │
         └────┬───┘  └───┬────┘  └────┬────┘
              │          │            │
         ┌────▼──────────▼────────────▼───┐
         │          MariaDB + Redis       │
         └────────────────────────────────┘
```

## License

MIT
