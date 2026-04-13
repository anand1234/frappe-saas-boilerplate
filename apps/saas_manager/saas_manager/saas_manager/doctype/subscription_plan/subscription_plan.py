import json

import frappe
from frappe.model.document import Document


class SubscriptionPlan(Document):
    def validate(self):
        self.plan_code = self.plan_code.lower().strip().replace(" ", "_")

        if self.apps_to_install:
            try:
                apps = json.loads(self.apps_to_install)
                if not isinstance(apps, list):
                    frappe.throw("Apps to Install must be a JSON array")
            except json.JSONDecodeError:
                frappe.throw("Apps to Install must be valid JSON")

    def get_apps_list(self):
        """Return the list of apps to install for this plan."""
        if not self.apps_to_install:
            return []
        return json.loads(self.apps_to_install)

    def get_features_dict(self):
        """Return features as a dict of {feature_code: feature_value}."""
        return {
            f.feature_code: f.feature_value
            for f in self.features
            if f.is_enabled
        }
