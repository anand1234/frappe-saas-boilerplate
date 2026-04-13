import frappe
from frappe import _


@frappe.whitelist(allow_guest=True)
def check_subdomain(subdomain):
    """Check if a subdomain is available for registration."""
    subdomain = (subdomain or "").lower().strip()

    if not subdomain:
        return {"available": False, "message": _("Subdomain is required")}

    if len(subdomain) < 3:
        return {"available": False, "message": _("Subdomain must be at least 3 characters")}

    from saas_manager.saas_manager.doctype.saas_tenant.saas_tenant import RESERVED_SUBDOMAINS

    if subdomain in RESERVED_SUBDOMAINS:
        return {"available": False, "message": _("This subdomain is reserved")}

    exists = frappe.db.exists("SaaS Tenant", {"subdomain": subdomain})
    if exists:
        return {"available": False, "message": _("This subdomain is already taken")}

    return {"available": True, "message": _("Subdomain is available")}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def create_tenant(tenant_name, subdomain, admin_email, plan=None, admin_first_name=None, admin_last_name=None):
    """
    Public signup endpoint — creates a new SaaS Tenant.

    The after_insert hook on SaaS Tenant automatically enqueues
    site provisioning as a background job.
    """
    # Validate required fields
    if not tenant_name or not subdomain or not admin_email:
        frappe.throw(_("Tenant name, subdomain, and admin email are required"))

    # Validate email format
    frappe.utils.validate_email_address(admin_email, throw=True)

    # Check subdomain availability
    availability = check_subdomain(subdomain)
    if not availability.get("available"):
        frappe.throw(availability.get("message"))

    # Use default plan if none specified
    if not plan:
        settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
        plan = settings.default_plan

    # Create the tenant document
    tenant = frappe.new_doc("SaaS Tenant")
    tenant.tenant_name = tenant_name
    tenant.subdomain = subdomain
    tenant.admin_email = admin_email
    tenant.admin_first_name = admin_first_name
    tenant.admin_last_name = admin_last_name
    tenant.plan = plan
    tenant.status = "Pending"
    tenant.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "tenant": tenant.name,
        "site_name": tenant.site_name,
        "status": tenant.status,
        "message": _("Tenant created successfully. Provisioning will begin shortly."),
    }
