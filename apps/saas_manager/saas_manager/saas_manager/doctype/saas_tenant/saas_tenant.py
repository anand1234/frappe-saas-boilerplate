import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime, add_days, getdate


RESERVED_SUBDOMAINS = {
    "www", "mail", "ftp", "admin", "api", "app", "blog", "cdn",
    "dev", "docs", "help", "manage", "ns1", "ns2", "smtp", "pop",
    "imap", "test", "staging", "demo", "status", "support", "traefik",
}


class SaaSTenant(Document):
    def validate(self):
        self.validate_subdomain()
        self.set_site_name()
        self.sync_plan_limits()
        self.set_trial_end_date()

    def validate_subdomain(self):
        """Ensure subdomain is valid and not reserved."""
        subdomain = (self.subdomain or "").lower().strip()

        if not re.match(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$", subdomain):
            frappe.throw(
                _("Subdomain must be lowercase alphanumeric with optional hyphens, "
                  "3-63 characters, and cannot start or end with a hyphen.")
            )

        if subdomain in RESERVED_SUBDOMAINS:
            frappe.throw(_("'{0}' is a reserved subdomain").format(subdomain))

        self.subdomain = subdomain

    def set_site_name(self):
        """Build FQDN from subdomain + base domain."""
        settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
        self.site_name = f"{self.subdomain}.{settings.base_domain}"

    def sync_plan_limits(self):
        """Copy limits from the subscription plan."""
        if self.plan:
            plan_doc = frappe.get_cached_doc("Subscription Plan", self.plan)
            self.max_users = plan_doc.max_users
            self.max_storage_mb = plan_doc.max_storage_mb

    def set_trial_end_date(self):
        """Set trial end date based on plan's trial_days."""
        if self.is_new() and self.plan and not self.trial_end_date:
            plan_doc = frappe.get_cached_doc("Subscription Plan", self.plan)
            if plan_doc.trial_days:
                self.trial_end_date = add_days(getdate(), plan_doc.trial_days)

    def after_insert(self):
        """Handled by hooks.py — triggers provisioning."""
        pass

    def suspend(self):
        """Suspend the tenant site (put in maintenance mode)."""
        self.status = "Suspended"
        self.suspended_at = now_datetime()
        self.save(ignore_permissions=True)

    def reactivate(self):
        """Reactivate a suspended tenant."""
        if self.status != "Suspended":
            frappe.throw(_("Only suspended tenants can be reactivated"))
        self.status = "Active"
        self.suspended_at = None
        self.save(ignore_permissions=True)
