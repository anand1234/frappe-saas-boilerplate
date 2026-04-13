"""
Razorpay SDK wrappers for SaaS billing operations.

All functions read API keys from SaaS Settings.
"""

import frappe


def get_razorpay_client():
    """Get a configured Razorpay client."""
    import razorpay

    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    key_id = settings.razorpay_key_id
    key_secret = settings.get_password("razorpay_key_secret")

    if not key_id or not key_secret:
        frappe.throw("Razorpay credentials not configured in SaaS Settings")

    return razorpay.Client(auth=(key_id, key_secret))


def create_subscription(plan_id, customer_email, customer_name, total_count=120):
    """
    Create a Razorpay subscription.

    Args:
        plan_id: Razorpay Plan ID
        customer_email: Customer email
        customer_name: Customer name
        total_count: Total billing cycles (120 = 10 years monthly)
    """
    client = get_razorpay_client()
    return client.subscription.create({
        "plan_id": plan_id,
        "total_count": total_count,
        "customer_notify": 1,
        "notes": {
            "customer_email": customer_email,
            "customer_name": customer_name,
        },
    })


def cancel_subscription(subscription_id, cancel_at_cycle_end=True):
    """Cancel a Razorpay subscription."""
    client = get_razorpay_client()
    return client.subscription.cancel(
        subscription_id,
        {"cancel_at_cycle_end": 1 if cancel_at_cycle_end else 0},
    )


def fetch_subscription(subscription_id):
    """Fetch subscription details from Razorpay."""
    client = get_razorpay_client()
    return client.subscription.fetch(subscription_id)


def verify_payment_signature(payment_id, subscription_id, signature):
    """Verify a Razorpay payment signature."""
    client = get_razorpay_client()
    return client.utility.verify_subscription_payment_signature({
        "razorpay_payment_id": payment_id,
        "razorpay_subscription_id": subscription_id,
        "razorpay_signature": signature,
    })
