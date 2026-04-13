#!/bin/bash
# =============================================================================
# First-time setup: Create the management site and install apps
# =============================================================================
# Usage: ./scripts/setup-manager-site.sh
# =============================================================================

set -euo pipefail

# Load env vars
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

MANAGER_SITE="${MANAGER_SITE:-manage.localhost}"
DB_ROOT_PASSWORD="${DB_ROOT_PASSWORD:-admin}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin}"

echo "============================================="
echo "  Setting up management site: ${MANAGER_SITE}"
echo "============================================="

# Wait for services to be healthy
echo "[1/6] Waiting for database..."
until docker compose exec -T db healthcheck.sh --connect --innodb_initialized 2>/dev/null; do
    echo "  Waiting for MariaDB..."
    sleep 5
done
echo "  Database is ready."

echo "[2/6] Waiting for Redis..."
until docker compose exec -T redis-cache redis-cli ping 2>/dev/null | grep -q PONG; do
    echo "  Waiting for Redis..."
    sleep 3
done
echo "  Redis is ready."

# Create the management site
echo "[3/6] Creating management site..."
docker compose exec -T backend bench new-site "${MANAGER_SITE}" \
    --mariadb-root-password "${DB_ROOT_PASSWORD}" \
    --admin-password "${ADMIN_PASSWORD}" \
    --install-app frappe \
    --no-mariadb-socket \
    || echo "  Site may already exist, continuing..."

# Install ERPNext (subscription/payment modules)
echo "[4/6] Installing ERPNext..."
docker compose exec -T backend bench --site "${MANAGER_SITE}" install-app erpnext \
    || echo "  ERPNext may already be installed, continuing..."

# Install saas_manager
echo "[5/6] Installing SaaS Manager..."
docker compose exec -T backend bench --site "${MANAGER_SITE}" install-app saas_manager \
    || echo "  SaaS Manager may already be installed, continuing..."

# Run migrations
echo "[6/6] Running migrations..."
docker compose exec -T backend bench --site "${MANAGER_SITE}" migrate

echo ""
echo "============================================="
echo "  Management site is ready!"
echo "  URL: https://${MANAGER_SITE}"
echo "  Admin: Administrator / ${ADMIN_PASSWORD}"
echo "============================================="
