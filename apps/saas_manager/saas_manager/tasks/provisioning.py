import json
import secrets
import string

import frappe
from frappe import _
from frappe.utils import now_datetime


def enqueue_site_creation(doc, method):
    """
    Called after SaaS Tenant insert (via hooks.py doc_events).
    Enqueues the actual site creation as a long-running background job.
    """
    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")

    if not settings.enable_auto_provisioning:
        frappe.msgprint(_("Auto-provisioning is disabled. Create the site manually."))
        return

    frappe.enqueue(
        "saas_manager.tasks.provisioning.create_tenant_site",
        tenant=doc.name,
        queue="long",
        timeout=1200,
        is_async=True,
    )


def create_tenant_site(tenant):
    """
    Background job: Create a new Frappe site for a tenant.

    Steps:
    1. Update status to Provisioning
    2. Generate admin password
    3. Create site via bench CLI
    4. Install apps based on plan
    5. Set up admin user
    6. Update status to Active
    7. Send welcome email
    """
    from saas_manager.utils.site_operations import (
        create_site,
        install_app_on_site,
        create_user_on_site,
    )

    doc = frappe.get_doc("SaaS Tenant", tenant)

    try:
        # Step 1: Update status
        doc.status = "Provisioning"
        doc.save(ignore_permissions=True)
        frappe.db.commit()

        # Step 2: Generate credentials
        admin_password = _generate_password()

        # Step 3: Create the site
        site_name = doc.site_name
        db_root_password = frappe.conf.get("root_password") or frappe.conf.get("db_root_password")

        create_site(
            site_name=site_name,
            db_root_password=db_root_password,
            admin_password=admin_password,
        )

        # Step 4: Install apps
        apps_to_install = _get_apps_for_tenant(doc)
        for app in apps_to_install:
            install_app_on_site(site_name, app)

        # Step 5: Create admin user on the new site
        create_user_on_site(
            site_name=site_name,
            email=doc.admin_email,
            first_name=doc.admin_first_name or doc.tenant_name,
            last_name=doc.admin_last_name or "",
            password=admin_password,
            role="System Manager",
        )

        # Step 6: Mark as active
        doc.reload()
        doc.status = "Active"
        doc.provisioned_at = now_datetime()
        doc.apps_installed = json.dumps(apps_to_install)
        doc.save(ignore_permissions=True)
        frappe.db.commit()

        # Step 7: Send welcome email
        _send_welcome_email(doc, admin_password)

        frappe.logger().info(f"Tenant site {site_name} provisioned successfully")

    except Exception as e:
        frappe.db.rollback()
        doc.reload()
        doc.status = "Failed"
        doc.save(ignore_permissions=True)
        frappe.db.commit()

        frappe.logger().error(f"Failed to provision tenant {tenant}: {str(e)}")
        frappe.log_error(
            title=f"Tenant Provisioning Failed: {tenant}",
            message=frappe.get_traceback(),
        )

        # Notify admin
        settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
        if settings.admin_notification_email:
            frappe.sendmail(
                recipients=[settings.admin_notification_email],
                subject=f"Tenant Provisioning Failed: {doc.tenant_name}",
                message=f"Failed to provision tenant {doc.tenant_name} ({doc.site_name}).\n\nError: {str(e)}",
            )


def _get_apps_for_tenant(tenant_doc):
    """Determine which apps to install based on plan + global defaults."""
    apps = []

    # Global default apps
    settings = frappe.get_cached_doc("SaaS Settings", "SaaS Settings")
    if settings.default_apps:
        apps.extend(json.loads(settings.default_apps))

    # Plan-specific apps
    if tenant_doc.plan:
        plan = frappe.get_cached_doc("Subscription Plan", tenant_doc.plan)
        apps.extend(plan.get_apps_list())

    # Deduplicate while preserving order
    seen = set()
    unique_apps = []
    for app in apps:
        if app not in seen:
            seen.add(app)
            unique_apps.append(app)

    return unique_apps


def _generate_password(length=16):
    """Generate a secure random password."""
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _send_welcome_email(tenant_doc, admin_password):
    """Send welcome email to the new tenant admin."""
    try:
        frappe.sendmail(
            recipients=[tenant_doc.admin_email],
            subject=f"Welcome to {tenant_doc.tenant_name}!",
            template="welcome",
            args={
                "tenant_name": tenant_doc.tenant_name,
                "site_url": f"https://{tenant_doc.site_name}",
                "admin_email": tenant_doc.admin_email,
                "admin_password": admin_password,
            },
            header=["Welcome!", "green"],
        )
    except Exception:
        frappe.log_error(
            title=f"Welcome email failed: {tenant_doc.name}",
            message=frappe.get_traceback(),
        )
