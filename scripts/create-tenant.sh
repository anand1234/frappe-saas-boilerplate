#!/bin/bash
# =============================================================================
# Create a new tenant via the SaaS Manager API
# =============================================================================
# Usage: ./scripts/create-tenant.sh <subdomain> <admin-email> [plan]
# Example: ./scripts/create-tenant.sh acme admin@acme.com starter
# =============================================================================

set -euo pipefail

if [ $# -lt 2 ]; then
    echo "Usage: $0 <subdomain> <admin-email> [plan]"
    echo "Example: $0 acme admin@acme.com starter"
    exit 1
fi

# Load env vars
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

SUBDOMAIN="$1"
ADMIN_EMAIL="$2"
PLAN="${3:-free}"
MANAGER_SITE="${MANAGER_SITE:-manage.localhost}"

echo "Creating tenant: ${SUBDOMAIN}"
echo "  Admin email: ${ADMIN_EMAIL}"
echo "  Plan: ${PLAN}"
echo ""

docker compose exec -T backend bench --site "${MANAGER_SITE}" execute \
    saas_manager.api.signup.create_tenant \
    --kwargs "{\"tenant_name\": \"${SUBDOMAIN}\", \"subdomain\": \"${SUBDOMAIN}\", \"admin_email\": \"${ADMIN_EMAIL}\", \"plan\": \"${PLAN}\"}"

echo ""
echo "Tenant creation enqueued. Check status in the SaaS Manager dashboard."
