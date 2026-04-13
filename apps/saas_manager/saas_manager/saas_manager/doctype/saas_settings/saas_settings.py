import frappe
from frappe.model.document import Document


class SaaSSettings(Document):
    def validate(self):
        if self.default_apps:
            import json

            try:
                apps = json.loads(self.default_apps)
                if not isinstance(apps, list):
                    frappe.throw("Default Apps must be a JSON array of app names")
            except json.JSONDecodeError:
                frappe.throw("Default Apps must be valid JSON")


def get_settings():
    """Get SaaS Settings singleton — cached."""
    return frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
