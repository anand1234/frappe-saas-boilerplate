import frappe
from frappe.utils import now_datetime


def collect_usage_metrics():
    """
    Hourly task: Collect usage metrics from all active tenant sites.
    Updates user count, storage usage, and last activity on each tenant.
    """
    from saas_manager.utils.site_operations import get_site_config

    tenants = frappe.get_all(
        "SaaS Tenant",
        filters={"status": "Active"},
        fields=["name", "site_name"],
    )

    for tenant in tenants:
        try:
            _collect_tenant_metrics(tenant)
        except Exception:
            frappe.log_error(
                title=f"Metering failed: {tenant.name}",
                message=frappe.get_traceback(),
            )

    frappe.db.commit()


def _collect_tenant_metrics(tenant):
    """
    Collect metrics from a single tenant site.

    Uses frappe.connect to the tenant's database to query their data.
    """
    try:
        # Connect to tenant's site database
        site_config = _read_site_config(tenant.site_name)
        if not site_config:
            return

        # We query the tenant DB directly using the management site's connection
        # by temporarily switching the database context
        db_name = site_config.get("db_name", f"_{tenant.site_name.replace('.', '_')}")

        # Count active users
        user_count = frappe.db.sql(
            f"SELECT COUNT(*) FROM `{db_name}`.`tabUser` WHERE enabled = 1 AND user_type = 'System User'",
            as_list=True,
        )
        current_users = user_count[0][0] if user_count else 0

        # Calculate storage usage (sum of file sizes in MB)
        storage = frappe.db.sql(
            f"SELECT COALESCE(SUM(file_size), 0) / (1024 * 1024) FROM `{db_name}`.`tabFile`",
            as_list=True,
        )
        storage_mb = round(storage[0][0], 2) if storage else 0

        # Get last activity timestamp
        last_activity = frappe.db.sql(
            f"SELECT MAX(creation) FROM `{db_name}`.`tabActivity Log`",
            as_list=True,
        )
        last_activity_dt = last_activity[0][0] if last_activity and last_activity[0][0] else None

        # Update the tenant document
        frappe.db.set_value("SaaS Tenant", tenant.name, {
            "current_users": current_users,
            "storage_used_mb": storage_mb,
            "last_activity": last_activity_dt,
        }, update_modified=False)

        # Log the metrics
        frappe.get_doc({
            "doctype": "Tenant Activity Log",
            "tenant": tenant.name,
            "activity_type": "Users",
            "metric_name": "active_users",
            "metric_value": current_users,
            "timestamp": now_datetime(),
        }).insert(ignore_permissions=True)

        frappe.get_doc({
            "doctype": "Tenant Activity Log",
            "tenant": tenant.name,
            "activity_type": "Storage",
            "metric_name": "storage_mb",
            "metric_value": storage_mb,
            "timestamp": now_datetime(),
        }).insert(ignore_permissions=True)

    except Exception:
        raise


def _read_site_config(site_name):
    """Read a tenant site's site_config.json."""
    import json
    import os

    config_path = os.path.join(
        frappe.get_site_path(".."),
        site_name,
        "site_config.json",
    )

    if not os.path.exists(config_path):
        return None

    with open(config_path) as f:
        return json.load(f)
