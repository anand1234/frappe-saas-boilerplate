"""
Stripe SDK wrappers for SaaS billing operations.

All functions read API keys from SaaS Settings.
"""

import frappe


def get_stripe_client():
    """Get a configured Stripe client."""
    import stripe

    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    api_key = settings.get_password("stripe_secret_key")

    if not api_key:
        frappe.throw("Stripe API key not configured in SaaS Settings")

    stripe.api_key = api_key
    return stripe


def create_customer(email, name, metadata=None):
    """Create a Stripe customer."""
    stripe = get_stripe_client()
    return stripe.Customer.create(
        email=email,
        name=name,
        metadata=metadata or {},
    )


def create_checkout_session(customer_id, price_id, success_url, cancel_url, tenant_id=None):
    """
    Create a Stripe Checkout session for subscription signup.

    Returns the checkout session URL for redirect.
    """
    stripe = get_stripe_client()

    session = stripe.checkout.Session.create(
        customer=customer_id,
        payment_method_types=["card"],
        line_items=[{"price": price_id, "quantity": 1}],
        mode="subscription",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={"tenant_id": tenant_id} if tenant_id else {},
    )

    return session


def cancel_subscription(subscription_id, at_period_end=True):
    """Cancel a Stripe subscription."""
    stripe = get_stripe_client()

    if at_period_end:
        return stripe.Subscription.modify(
            subscription_id,
            cancel_at_period_end=True,
        )
    else:
        return stripe.Subscription.cancel(subscription_id)


def get_subscription(subscription_id):
    """Retrieve a Stripe subscription."""
    stripe = get_stripe_client()
    return stripe.Subscription.retrieve(subscription_id)


def create_billing_portal_session(customer_id, return_url):
    """Create a Stripe Billing Portal session for self-service management."""
    stripe = get_stripe_client()
    return stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=return_url,
    )
