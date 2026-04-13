import frappe


def after_install():
    """Run after app installation — seed default data."""
    create_default_plans()
    create_default_settings()
    frappe.db.commit()


def after_migrate():
    """Run after migrations — ensure defaults exist."""
    if not frappe.db.exists("SaaS Settings", "SaaS Settings"):
        create_default_settings()
        frappe.db.commit()


def create_default_settings():
    """Create the SaaS Settings singleton with defaults."""
    if frappe.db.exists("SaaS Settings", "SaaS Settings"):
        return

    settings = frappe.new_doc("SaaS Settings")
    settings.base_domain = "yoursaas.com"
    settings.enable_auto_provisioning = 1
    settings.suspend_after_days = 7
    settings.delete_after_days = 30
    settings.insert(ignore_permissions=True)


def create_default_plans():
    """Seed default subscription plans."""
    plans = [
        {
            "plan_name": "Free Trial",
            "plan_code": "free",
            "is_active": 1,
            "is_free": 1,
            "monthly_price": 0,
            "annual_price": 0,
            "trial_days": 14,
            "max_users": 3,
            "max_storage_mb": 500,
            "description": "14-day free trial with basic features",
        },
        {
            "plan_name": "Starter",
            "plan_code": "starter",
            "is_active": 1,
            "is_free": 0,
            "monthly_price": 29,
            "annual_price": 290,
            "trial_days": 0,
            "max_users": 10,
            "max_storage_mb": 5000,
            "description": "For small teams getting started",
        },
        {
            "plan_name": "Professional",
            "plan_code": "professional",
            "is_active": 1,
            "is_free": 0,
            "monthly_price": 99,
            "annual_price": 990,
            "trial_days": 0,
            "max_users": 50,
            "max_storage_mb": 25000,
            "description": "For growing businesses with advanced needs",
        },
    ]

    for plan_data in plans:
        if not frappe.db.exists("Subscription Plan", {"plan_code": plan_data["plan_code"]}):
            plan = frappe.new_doc("Subscription Plan")
            plan.update(plan_data)
            plan.insert(ignore_permissions=True)
