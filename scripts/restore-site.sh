#!/bin/bash
# =============================================================================
# Restore a site from backup
# =============================================================================
# Usage: ./scripts/restore-site.sh <site-name> <backup-sql-path> [backup-files-path]
# =============================================================================

set -euo pipefail

if [ $# -lt 2 ]; then
    echo "Usage: $0 <site-name> <backup-sql-path> [backup-files-path]"
    echo "Example: $0 acme.yoursaas.com /path/to/backup.sql.gz /path/to/files.tar"
    exit 1
fi

SITE_NAME="$1"
BACKUP_SQL="$2"
BACKUP_FILES="${3:-}"

# Load env vars
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

DB_ROOT_PASSWORD="${DB_ROOT_PASSWORD:-admin}"

echo "Restoring site: ${SITE_NAME}"
echo "  From backup: ${BACKUP_SQL}"

RESTORE_CMD="bench --site ${SITE_NAME} restore ${BACKUP_SQL} --mariadb-root-password ${DB_ROOT_PASSWORD}"

if [ -n "${BACKUP_FILES}" ]; then
    RESTORE_CMD="${RESTORE_CMD} --with-public-files ${BACKUP_FILES}"
fi

docker compose exec -T backend ${RESTORE_CMD}

echo "Restore completed. Running migrations..."
docker compose exec -T backend bench --site "${SITE_NAME}" migrate

echo "Site ${SITE_NAME} has been restored."
