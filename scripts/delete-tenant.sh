#!/bin/bash
# =============================================================================
# Delete a tenant site
# =============================================================================
# Usage: ./scripts/delete-tenant.sh <subdomain>
# =============================================================================

set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Usage: $0 <subdomain>"
    exit 1
fi

# Load env vars
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

SUBDOMAIN="$1"
SAAS_BASE_DOMAIN="${SAAS_BASE_DOMAIN:-yoursaas.com}"
SITE_NAME="${SUBDOMAIN}.${SAAS_BASE_DOMAIN}"
DB_ROOT_PASSWORD="${DB_ROOT_PASSWORD:-admin}"

echo "WARNING: This will permanently delete the site: ${SITE_NAME}"
echo "Press Ctrl+C to cancel, or wait 5 seconds to continue..."
sleep 5

echo "Backing up site before deletion..."
docker compose exec -T backend bench --site "${SITE_NAME}" backup --with-files || true

echo "Dropping site..."
docker compose exec -T backend bench drop-site "${SITE_NAME}" \
    --force \
    --mariadb-root-password "${DB_ROOT_PASSWORD}" \
    --no-backup

echo "Site ${SITE_NAME} has been deleted."
