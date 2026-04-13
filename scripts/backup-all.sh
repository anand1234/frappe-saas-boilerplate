#!/bin/bash
# =============================================================================
# Backup all Frappe sites
# =============================================================================
# Usage: ./scripts/backup-all.sh
# =============================================================================

set -euo pipefail

echo "Starting backup of all sites..."
echo "Time: $(date)"

docker compose exec -T backend bench --site all backup --with-files

echo ""
echo "Backup completed at $(date)"
echo "Backups are stored in the 'sites' Docker volume under each site's directory."
