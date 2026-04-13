import frappe
from frappe import _
from frappe.utils import now_datetime


@frappe.whitelist(allow_guest=True)
def get_tenant_status(tenant):
    """Get the current provisioning status of a tenant (for polling)."""
    if not frappe.db.exists("SaaS Tenant", tenant):
        frappe.throw(_("Tenant not found"), frappe.DoesNotExistError)

    doc = frappe.get_doc("SaaS Tenant", tenant)
    return {
        "tenant": doc.name,
        "site_name": doc.site_name,
        "status": doc.status,
        "provisioned_at": doc.provisioned_at,
    }


@frappe.whitelist()
def suspend_tenant(tenant):
    """Suspend a tenant — puts their site in maintenance mode."""
    doc = frappe.get_doc("SaaS Tenant", tenant)

    if doc.status != "Active":
        frappe.throw(_("Only active tenants can be suspended"))

    doc.suspend()

    # Put the site in maintenance mode
    from saas_manager.utils.site_operations import set_maintenance_mode
    set_maintenance_mode(doc.site_name, enabled=True)

    frappe.msgprint(_("Tenant {0} has been suspended").format(doc.tenant_name))


@frappe.whitelist()
def reactivate_tenant(tenant):
    """Reactivate a suspended tenant."""
    doc = frappe.get_doc("SaaS Tenant", tenant)
    doc.reactivate()

    # Remove maintenance mode
    from saas_manager.utils.site_operations import set_maintenance_mode
    set_maintenance_mode(doc.site_name, enabled=False)

    frappe.msgprint(_("Tenant {0} has been reactivated").format(doc.tenant_name))


@frappe.whitelist()
def delete_tenant(tenant):
    """Enqueue tenant deletion as a background job."""
    doc = frappe.get_doc("SaaS Tenant", tenant)

    if doc.status not in ("Suspended", "Cancelled", "Failed"):
        frappe.throw(_("Tenant must be suspended or cancelled before deletion"))

    doc.status = "Deleted"
    doc.save(ignore_permissions=True)

    # Enqueue site deletion
    frappe.enqueue(
        "saas_manager.utils.site_operations.drop_site",
        site_name=doc.site_name,
        queue="long",
        timeout=600,
    )

    frappe.msgprint(_("Tenant {0} is being deleted").format(doc.tenant_name))


@frappe.whitelist()
def get_tenant_usage(tenant):
    """Return current usage metrics for a tenant."""
    doc = frappe.get_doc("SaaS Tenant", tenant)
    return {
        "current_users": doc.current_users,
        "max_users": doc.max_users,
        "storage_used_mb": doc.storage_used_mb,
        "max_storage_mb": doc.max_storage_mb,
        "last_activity": doc.last_activity,
    }


def handle_status_change(doc, method):
    """Called on SaaS Tenant on_update — log status transitions."""
    if doc.has_value_changed("status"):
        frappe.get_doc({
            "doctype": "Tenant Activity Log",
            "tenant": doc.name,
            "activity_type": "Custom",
            "metric_name": "status_change",
            "details": f"Status changed to {doc.status}",
        }).insert(ignore_permissions=True)
