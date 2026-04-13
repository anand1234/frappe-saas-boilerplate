app_name = "saas_manager"
app_title = "SaaS Manager"
app_publisher = "Your Company"
app_description = "Multi-tenant SaaS management for Frappe"
app_email = "dev@yoursaas.com"
app_license = "MIT"
app_version = "0.1.0"

required_apps = ["frappe"]

# ---------------------------------------------------------------------------
# Website Routes
# ---------------------------------------------------------------------------
website_route_rules = [
    {"from_route": "/signup", "to_route": "signup"},
    {"from_route": "/pricing", "to_route": "pricing"},
    {"from_route": "/provision-status/<tenant>", "to_route": "provision_status"},
]

# ---------------------------------------------------------------------------
# Doc Events
# ---------------------------------------------------------------------------
doc_events = {
    "SaaS Tenant": {
        "after_insert": "saas_manager.tasks.provisioning.enqueue_site_creation",
        "on_update": "saas_manager.api.tenant.handle_status_change",
    }
}

# ---------------------------------------------------------------------------
# Scheduler Events
# ---------------------------------------------------------------------------
scheduler_events = {
    "daily": [
        "saas_manager.tasks.billing.check_trial_expirations",
        "saas_manager.tasks.cleanup.suspend_overdue_tenants",
        "saas_manager.tasks.cleanup.delete_abandoned_tenants",
    ],
    "hourly": [
        "saas_manager.tasks.metering.collect_usage_metrics",
    ],
    "cron": {
        "0 2 * * *": [
            "saas_manager.tasks.billing.sync_subscriptions",
        ]
    },
}

# ---------------------------------------------------------------------------
# Fixtures (seeded on install)
# ---------------------------------------------------------------------------
fixtures = [
    {
        "dt": "Subscription Plan",
        "filters": [["is_active", "=", 1]],
    }
]

# ---------------------------------------------------------------------------
# Setup Hooks
# ---------------------------------------------------------------------------
after_install = "saas_manager.setup.after_install"
after_migrate = "saas_manager.setup.after_migrate"

# ---------------------------------------------------------------------------
# Includes
# ---------------------------------------------------------------------------
# app_include_css = "/assets/saas_manager/css/saas_manager.css"
# app_include_js = "/assets/saas_manager/js/saas_manager.js"
