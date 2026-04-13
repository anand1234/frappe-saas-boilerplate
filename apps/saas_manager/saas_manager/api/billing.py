import json

import frappe
from frappe import _


@frappe.whitelist(allow_guest=True, methods=["POST"])
def stripe_webhook():
    """
    Handle Stripe webhook events.

    Verifies signature, processes event, creates Billing Event record,
    and updates tenant status accordingly.
    """
    import stripe

    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    secret = settings.get_password("stripe_webhook_secret")

    if not secret:
        frappe.throw(_("Stripe webhook secret not configured"), frappe.AuthenticationError)

    payload = frappe.request.data
    sig_header = frappe.request.headers.get("Stripe-Signature")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, secret)
    except (ValueError, stripe.error.SignatureVerificationError):
        frappe.throw(_("Invalid webhook signature"), frappe.AuthenticationError)

    event_type = event["type"]
    data = event["data"]["object"]

    # Map Stripe events to our billing event types
    event_map = {
        "checkout.session.completed": "Subscription Created",
        "invoice.paid": "Payment Received",
        "invoice.payment_failed": "Payment Failed",
        "customer.subscription.deleted": "Subscription Cancelled",
        "customer.subscription.updated": "Subscription Updated",
        "charge.refunded": "Refund",
    }

    billing_event_type = event_map.get(event_type)
    if not billing_event_type:
        return {"status": "ignored", "event_type": event_type}

    # Find the tenant by customer ID
    customer_id = data.get("customer")
    tenant = None
    if customer_id:
        tenant = frappe.db.get_value(
            "SaaS Tenant",
            {"customer_id": customer_id, "payment_gateway": "Stripe"},
            "name",
        )

    # Create billing event record
    billing_event = frappe.new_doc("Billing Event")
    billing_event.tenant = tenant
    billing_event.event_type = billing_event_type
    billing_event.gateway = "Stripe"
    billing_event.gateway_event_id = event["id"]
    billing_event.amount = data.get("amount_paid", data.get("amount", 0)) / 100
    billing_event.currency = (data.get("currency") or "usd").upper()
    billing_event.raw_payload = json.dumps(event, default=str)
    billing_event.insert(ignore_permissions=True)

    # Handle specific events
    if tenant:
        _handle_stripe_event(tenant, billing_event_type, data)

    frappe.db.commit()
    return {"status": "processed", "event_type": event_type}


def _handle_stripe_event(tenant_name, event_type, data):
    """Update tenant status based on Stripe event."""
    tenant = frappe.get_doc("SaaS Tenant", tenant_name)

    if event_type == "Subscription Created":
        tenant.subscription_id = data.get("subscription")
        tenant.status = "Active"
        tenant.save(ignore_permissions=True)

    elif event_type == "Payment Failed":
        # Don't immediately suspend — the billing task handles grace periods
        pass

    elif event_type == "Subscription Cancelled":
        tenant.status = "Cancelled"
        tenant.save(ignore_permissions=True)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def razorpay_webhook():
    """
    Handle Razorpay webhook events.

    Verifies signature, processes event, creates Billing Event record.
    """
    import hmac
    import hashlib

    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    secret = settings.get_password("razorpay_webhook_secret")

    if not secret:
        frappe.throw(_("Razorpay webhook secret not configured"), frappe.AuthenticationError)

    payload = frappe.request.data
    sig_header = frappe.request.headers.get("X-Razorpay-Signature")

    # Verify signature
    expected = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected, sig_header or ""):
        frappe.throw(_("Invalid webhook signature"), frappe.AuthenticationError)

    event = json.loads(payload)
    event_type = event.get("event")
    data = event.get("payload", {})

    event_map = {
        "subscription.activated": "Subscription Created",
        "subscription.charged": "Payment Received",
        "subscription.halted": "Payment Failed",
        "subscription.cancelled": "Subscription Cancelled",
        "payment.captured": "Payment Received",
        "refund.processed": "Refund",
    }

    billing_event_type = event_map.get(event_type)
    if not billing_event_type:
        return {"status": "ignored", "event_type": event_type}

    # Find tenant by subscription ID
    subscription_data = data.get("subscription", {}).get("entity", {})
    subscription_id = subscription_data.get("id")
    tenant = None
    if subscription_id:
        tenant = frappe.db.get_value(
            "SaaS Tenant",
            {"subscription_id": subscription_id, "payment_gateway": "Razorpay"},
            "name",
        )

    billing_event_doc = frappe.new_doc("Billing Event")
    billing_event_doc.tenant = tenant
    billing_event_doc.event_type = billing_event_type
    billing_event_doc.gateway = "Razorpay"
    billing_event_doc.gateway_event_id = event.get("event_id", "")
    payment = data.get("payment", {}).get("entity", {})
    billing_event_doc.amount = (payment.get("amount", 0)) / 100
    billing_event_doc.currency = (payment.get("currency") or "INR").upper()
    billing_event_doc.raw_payload = json.dumps(event, default=str)
    billing_event_doc.insert(ignore_permissions=True)

    frappe.db.commit()
    return {"status": "processed", "event_type": event_type}
