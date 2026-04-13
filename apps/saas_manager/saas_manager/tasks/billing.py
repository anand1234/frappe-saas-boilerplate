import frappe
from frappe.utils import getdate, today, add_days


def check_trial_expirations():
    """
    Daily task: Check for tenants whose trial has expired.
    Sends notifications and marks them for suspension.
    """
    expired_tenants = frappe.get_all(
        "SaaS Tenant",
        filters={
            "status": "Active",
            "trial_end_date": ["<", today()],
            "subscription_id": ["is", "not set"],
        },
        fields=["name", "tenant_name", "admin_email", "trial_end_date", "site_name"],
    )

    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    grace_days = settings.suspend_after_days or 7

    for tenant in expired_tenants:
        days_expired = (getdate() - getdate(tenant.trial_end_date)).days

        if days_expired >= grace_days:
            # Suspend the tenant
            doc = frappe.get_doc("SaaS Tenant", tenant.name)
            doc.suspend()

            from saas_manager.utils.site_operations import set_maintenance_mode
            set_maintenance_mode(doc.site_name, enabled=True)

            frappe.logger().info(f"Suspended tenant {tenant.name} — trial expired {days_expired} days ago")

        elif days_expired == 1:
            # Send trial expired notification
            frappe.sendmail(
                recipients=[tenant.admin_email],
                subject=f"Your trial has expired — {tenant.tenant_name}",
                template="trial_expiring",
                args={
                    "tenant_name": tenant.tenant_name,
                    "grace_days": grace_days - days_expired,
                    "site_url": f"https://{tenant.site_name}",
                },
            )

    frappe.db.commit()


def sync_subscriptions():
    """
    Daily task (2 AM): Sync subscription statuses from payment gateways.
    Checks for payment failures, cancellations, and updates tenant status.
    """
    # Sync Stripe subscriptions
    _sync_stripe_subscriptions()

    # Sync Razorpay subscriptions
    _sync_razorpay_subscriptions()

    frappe.db.commit()


def _sync_stripe_subscriptions():
    """Check active Stripe subscriptions for any status changes."""
    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    stripe_key = settings.get_password("stripe_secret_key")

    if not stripe_key:
        return

    import stripe
    stripe.api_key = stripe_key

    tenants = frappe.get_all(
        "SaaS Tenant",
        filters={
            "status": ["in", ["Active", "Suspended"]],
            "payment_gateway": "Stripe",
            "subscription_id": ["is", "set"],
        },
        fields=["name", "subscription_id"],
    )

    for tenant in tenants:
        try:
            sub = stripe.Subscription.retrieve(tenant.subscription_id)
            if sub.status in ("canceled", "unpaid"):
                doc = frappe.get_doc("SaaS Tenant", tenant.name)
                doc.status = "Cancelled" if sub.status == "canceled" else "Suspended"
                doc.save(ignore_permissions=True)
        except Exception:
            frappe.log_error(
                title=f"Stripe sync failed: {tenant.name}",
                message=frappe.get_traceback(),
            )


def _sync_razorpay_subscriptions():
    """Check active Razorpay subscriptions for any status changes."""
    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    key_id = settings.razorpay_key_id
    key_secret = settings.get_password("razorpay_key_secret")

    if not key_id or not key_secret:
        return

    import razorpay
    client = razorpay.Client(auth=(key_id, key_secret))

    tenants = frappe.get_all(
        "SaaS Tenant",
        filters={
            "status": ["in", ["Active", "Suspended"]],
            "payment_gateway": "Razorpay",
            "subscription_id": ["is", "set"],
        },
        fields=["name", "subscription_id"],
    )

    for tenant in tenants:
        try:
            sub = client.subscription.fetch(tenant.subscription_id)
            if sub.get("status") in ("cancelled", "halted"):
                doc = frappe.get_doc("SaaS Tenant", tenant.name)
                doc.status = "Cancelled" if sub["status"] == "cancelled" else "Suspended"
                doc.save(ignore_permissions=True)
        except Exception:
            frappe.log_error(
                title=f"Razorpay sync failed: {tenant.name}",
                message=frappe.get_traceback(),
            )
