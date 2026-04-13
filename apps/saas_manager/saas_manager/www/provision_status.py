import frappe

no_cache = 1


def get_context(context):
    context.no_cache = 1
    context.title = "Setting Up Your Account"

    tenant = frappe.form_dict.get("tenant")
    if tenant and frappe.db.exists("SaaS Tenant", tenant):
        doc = frappe.get_doc("SaaS Tenant", tenant)
        context.tenant = doc.name
        context.tenant_name = doc.tenant_name
        context.site_name = doc.site_name
        context.status = doc.status
    else:
        context.tenant = None
        context.status = "Not Found"
