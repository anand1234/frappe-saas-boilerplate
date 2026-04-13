from frappe import _


def get_data():
    return [
        {
            "module_name": "SaaS Manager",
            "category": "Modules",
            "label": _("SaaS Manager"),
            "icon": "octicon octicon-server",
            "type": "module",
            "description": _("Multi-tenant SaaS management"),
        }
    ]
