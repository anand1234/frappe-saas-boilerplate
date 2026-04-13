#!/bin/bash
# =============================================================================
# Run migrations on all sites (after an upgrade)
# =============================================================================
# Usage: ./scripts/migrate-all.sh
# =============================================================================

set -euo pipefail

echo "Running migrations on all sites..."
echo "Time: $(date)"

docker compose exec -T backend bench --site all migrate

echo ""
echo "Migrations completed at $(date)"
