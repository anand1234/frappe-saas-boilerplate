import frappe

no_cache = 1


def get_context(context):
    context.no_cache = 1
    context.title = "Pricing"

    context.plans = frappe.get_all(
        "Subscription Plan",
        filters={"is_active": 1},
        fields=[
            "plan_name", "plan_code", "monthly_price", "annual_price",
            "max_users", "max_storage_mb", "trial_days", "description", "is_free",
        ],
        order_by="monthly_price asc",
    )

    # Get features for each plan
    for plan in context.plans:
        plan.features = frappe.get_all(
            "Plan Feature",
            filters={"parent": plan.plan_code, "parenttype": "Subscription Plan", "is_enabled": 1},
            fields=["feature_name", "feature_value"],
            order_by="idx asc",
        )
