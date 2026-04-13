import frappe
from frappe.utils import getdate, today, add_days


def suspend_overdue_tenants():
    """
    Daily task: Suspend tenants that are overdue on payment.
    Checks for tenants past their grace period after trial expiration
    or payment failure.
    """
    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    suspend_days = settings.suspend_after_days or 7

    cutoff_date = add_days(today(), -suspend_days)

    # Find active tenants with expired trials and no subscription
    overdue = frappe.get_all(
        "SaaS Tenant",
        filters={
            "status": "Active",
            "trial_end_date": ["<", cutoff_date],
            "subscription_id": ["is", "not set"],
        },
        fields=["name", "site_name", "tenant_name"],
    )

    for tenant in overdue:
        try:
            doc = frappe.get_doc("SaaS Tenant", tenant.name)
            doc.suspend()

            from saas_manager.utils.site_operations import set_maintenance_mode
            set_maintenance_mode(doc.site_name, enabled=True)

            frappe.logger().info(f"Auto-suspended overdue tenant: {tenant.name}")
        except Exception:
            frappe.log_error(
                title=f"Auto-suspend failed: {tenant.name}",
                message=frappe.get_traceback(),
            )

    frappe.db.commit()


def delete_abandoned_tenants():
    """
    Daily task: Permanently delete tenants that have been suspended
    beyond the configured retention period.
    """
    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    delete_days = settings.delete_after_days or 30

    cutoff_date = add_days(today(), -delete_days)

    # Find suspended tenants past the deletion cutoff
    abandoned = frappe.get_all(
        "SaaS Tenant",
        filters={
            "status": "Suspended",
            "suspended_at": ["<", cutoff_date],
        },
        fields=["name", "site_name", "tenant_name"],
    )

    for tenant in abandoned:
        try:
            # Drop the site
            from saas_manager.utils.site_operations import drop_site
            drop_site(tenant.site_name)

            # Mark as deleted
            frappe.db.set_value("SaaS Tenant", tenant.name, "status", "Deleted")
            frappe.logger().info(f"Auto-deleted abandoned tenant: {tenant.name}")
        except Exception:
            frappe.log_error(
                title=f"Auto-delete failed: {tenant.name}",
                message=frappe.get_traceback(),
            )

    frappe.db.commit()
