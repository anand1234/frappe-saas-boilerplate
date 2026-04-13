#!/bin/bash
# =============================================================================
# Daily backup cron job
# =============================================================================
# Add to crontab:
#   0 2 * * * /path/to/BoilerPlateApp/scripts/cron/daily-backup.sh >> /var/log/saas-backup.log 2>&1
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
LOG_FILE="/var/log/saas-backup-$(date +%Y%m%d).log"

cd "${PROJECT_DIR}"

# Load env vars
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"

echo "=== Daily Backup Started: $(date) ===" | tee -a "${LOG_FILE}"

# Run backups
bash scripts/backup-all.sh 2>&1 | tee -a "${LOG_FILE}"

# Clean old backup logs
find /var/log -name "saas-backup-*.log" -mtime +${BACKUP_RETENTION_DAYS} -delete 2>/dev/null || true

echo "=== Daily Backup Completed: $(date) ===" | tee -a "${LOG_FILE}"
