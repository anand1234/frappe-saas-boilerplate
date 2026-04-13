# =============================================================================
# Frappe SaaS Boilerplate — Custom Docker Image
# =============================================================================
# Builds a Frappe image with saas_manager (and optionally ERPNext) baked in.
#
# Build:
#   export APPS_JSON_BASE64=$(base64 -w 0 apps.json)
#   docker build \
#     --build-arg APPS_JSON_BASE64=$APPS_JSON_BASE64 \
#     --build-arg FRAPPE_VERSION=v16 \
#     -t your-registry/saas-app:latest .
# =============================================================================

ARG FRAPPE_VERSION=v16

# ---------------------------------------------------------------------------
# Stage 1: Build bench with all apps
# ---------------------------------------------------------------------------
FROM frappe/bench:latest AS builder

ARG APPS_JSON_BASE64
ARG FRAPPE_VERSION=v16

USER frappe

# Initialize bench with frappe
RUN bench init \
  --frappe-branch ${FRAPPE_VERSION} \
  --skip-redis-config-generation \
  --skip-assets \
  --verbose \
  frappe-bench

WORKDIR /home/frappe/frappe-bench

# Copy saas_manager app source into the build context
COPY --chown=frappe:frappe apps/saas_manager apps/saas_manager

# Decode and install apps from apps.json
RUN if [ -n "$APPS_JSON_BASE64" ]; then \
      echo "$APPS_JSON_BASE64" | base64 -d > apps.json && \
      bench setup requirements --dev && \
      cat apps.json | python -c "
import json, sys, subprocess
apps = json.load(sys.stdin)
for app in apps:
    url = app['url']
    branch = app.get('branch', 'main')
    if url.startswith('file://'):
        # Local app already copied
        app_name = url.split('/')[-1]
        subprocess.run(['bench', 'install-app', app_name], check=True)
    else:
        subprocess.run(['bench', 'get-app', '--branch', branch, url], check=True)
"; \
    fi

# Build static assets
RUN bench build --production

# ---------------------------------------------------------------------------
# Stage 2: Production image
# ---------------------------------------------------------------------------
FROM frappe/frappe-worker:${FRAPPE_VERSION} AS backend

# Copy the built bench (apps + sites framework)
COPY --from=builder --chown=frappe:frappe \
  /home/frappe/frappe-bench/apps /home/frappe/frappe-bench/apps
COPY --from=builder --chown=frappe:frappe \
  /home/frappe/frappe-bench/sites /home/frappe/frappe-bench/sites
COPY --from=builder --chown=frappe:frappe \
  /home/frappe/frappe-bench/env /home/frappe/frappe-bench/env

# ---------------------------------------------------------------------------
# Stage 3: Frontend (nginx) image
# ---------------------------------------------------------------------------
FROM frappe/frappe-nginx:${FRAPPE_VERSION} AS frontend

# Copy built assets for nginx to serve
COPY --from=builder --chown=frappe:frappe \
  /home/frappe/frappe-bench/sites /home/frappe/frappe-bench/sites
