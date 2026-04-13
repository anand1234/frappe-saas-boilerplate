"""
Authentication utilities for cross-site API communication.

The management site uses API keys to make authenticated requests
to tenant sites for metering, status checks, and admin operations.
"""

import frappe
from frappe import _


def validate_saas_api_key(headers=None):
    """
    Auth hook: Validate X-SaaS-API-Key header for inter-service communication.

    This is registered in hooks.py under auth_hooks and runs on every
    API request to the management site. It provides an alternative auth
    mechanism for service-to-service calls.
    """
    if headers is None:
        headers = frappe.request.headers if frappe.request else {}

    api_key = headers.get("X-SaaS-API-Key")
    if not api_key:
        return  # Not a SaaS API call — let normal auth handle it

    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    # Compare against stored encryption key as the master API key
    stored_key = settings.get_password("stripe_webhook_secret")  # Reuse or add dedicated field

    if api_key and stored_key and api_key == stored_key:
        frappe.set_user("Administrator")
    else:
        frappe.throw(_("Invalid SaaS API Key"), frappe.AuthenticationError)


def generate_api_key():
    """Generate a secure random API key for a tenant."""
    import secrets
    return secrets.token_urlsafe(32)


def get_tenant_api_headers(tenant_name):
    """
    Get authentication headers for making API calls to a tenant site.

    Uses the admin API key stored during provisioning.
    """
    tenant = frappe.get_doc("SaaS Tenant", tenant_name)
    return {
        "Authorization": f"token Administrator:{tenant.get_password('api_key', raise_exception=False) or ''}",
        "Content-Type": "application/json",
    }
