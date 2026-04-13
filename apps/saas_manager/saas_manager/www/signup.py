import frappe

no_cache = 1


def get_context(context):
    context.no_cache = 1
    context.title = "Sign Up"

    # Get active plans for the signup form
    context.plans = frappe.get_all(
        "Subscription Plan",
        filters={"is_active": 1},
        fields=[
            "plan_name", "plan_code", "monthly_price", "annual_price",
            "max_users", "max_storage_mb", "trial_days", "description", "is_free",
        ],
        order_by="monthly_price asc",
    )

    # Get base domain for subdomain preview
    if frappe.db.exists("SaaS Settings", "SaaS Settings"):
        context.base_domain = frappe.db.get_single_value("SaaS Settings", "base_domain")
    else:
        context.base_domain = "yoursaas.com"

    # Pre-select plan from URL parameter
    context.selected_plan = frappe.form_dict.get("plan", "")
