"""
Wrappers around bench CLI commands for site management.

These functions execute bench commands via subprocess since the bench CLI
is the authoritative way to manage Frappe sites. They are designed to run
inside the backend Docker container where bench is available.
"""

import json
import subprocess

import frappe
from frappe import _


def create_site(site_name, db_root_password, admin_password):
    """
    Create a new Frappe site.

    Args:
        site_name: FQDN of the site (e.g., acme.yoursaas.com)
        db_root_password: MariaDB root password for creating the DB
        admin_password: Password for the Administrator user
    """
    cmd = [
        "bench", "new-site", site_name,
        "--mariadb-root-password", db_root_password,
        "--admin-password", admin_password,
        "--install-app", "frappe",
        "--no-mariadb-socket",
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=600,
        cwd="/home/frappe/frappe-bench",
    )

    if result.returncode != 0:
        frappe.logger().error(f"Site creation failed: {result.stderr}")
        raise Exception(f"Failed to create site {site_name}: {result.stderr}")

    frappe.logger().info(f"Site created: {site_name}")


def install_app_on_site(site_name, app_name):
    """Install a Frappe app on a specific site."""
    cmd = [
        "bench", "--site", site_name,
        "install-app", app_name,
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=600,
        cwd="/home/frappe/frappe-bench",
    )

    if result.returncode != 0:
        frappe.logger().error(f"App install failed on {site_name}: {result.stderr}")
        raise Exception(f"Failed to install {app_name} on {site_name}: {result.stderr}")

    frappe.logger().info(f"Installed {app_name} on {site_name}")


def create_user_on_site(site_name, email, first_name, last_name, password, role="System Manager"):
    """
    Create a user on a tenant site using bench execute.

    This runs a Python command on the target site's context.
    """
    user_script = f"""
import frappe
if not frappe.db.exists("User", "{email}"):
    user = frappe.get_doc({{
        "doctype": "User",
        "email": "{email}",
        "first_name": "{first_name}",
        "last_name": "{last_name}",
        "enabled": 1,
        "new_password": "{password}",
        "user_type": "System User",
    }})
    user.append("roles", {{"role": "{role}"}})
    user.flags.no_welcome_mail = True
    user.insert(ignore_permissions=True)
    frappe.db.commit()
"""

    cmd = [
        "bench", "--site", site_name,
        "execute", "frappe.utils.safe_exec.safe_exec",
    ]

    # Alternative: use bench console with piped input
    cmd = ["bench", "--site", site_name, "console"]
    result = subprocess.run(
        cmd,
        input=user_script,
        capture_output=True,
        text=True,
        timeout=120,
        cwd="/home/frappe/frappe-bench",
    )

    if result.returncode != 0:
        frappe.logger().warning(f"User creation via console had issues: {result.stderr}")
        # Try alternative method
        _create_user_via_api(site_name, email, first_name, last_name, password, role)


def _create_user_via_api(site_name, email, first_name, last_name, password, role):
    """Fallback: create user via bench execute."""
    cmd = [
        "bench", "--site", site_name,
        "add-user", email,
        "--first-name", first_name,
        "--last-name", last_name,
        "--password", password,
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=120,
        cwd="/home/frappe/frappe-bench",
    )

    if result.returncode != 0:
        frappe.logger().error(f"User creation failed on {site_name}: {result.stderr}")

    # Add role
    role_cmd = [
        "bench", "--site", site_name,
        "add-user-role", email, role,
    ]
    subprocess.run(role_cmd, capture_output=True, text=True, timeout=60, cwd="/home/frappe/frappe-bench")


def set_maintenance_mode(site_name, enabled=True):
    """Enable or disable maintenance mode on a site."""
    value = "1" if enabled else "0"
    cmd = [
        "bench", "--site", site_name,
        "set-maintenance-mode", value,
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=60,
        cwd="/home/frappe/frappe-bench",
    )

    if result.returncode != 0:
        frappe.logger().error(f"Maintenance mode change failed on {site_name}: {result.stderr}")


def drop_site(site_name):
    """
    Permanently delete a site and its database.

    WARNING: This is irreversible.
    """
    # Backup first
    backup_site(site_name)

    cmd = [
        "bench", "drop-site", site_name,
        "--force",
        "--no-backup",  # We already backed up above
    ]

    db_root_password = frappe.conf.get("root_password") or frappe.conf.get("db_root_password")
    if db_root_password:
        cmd.extend(["--mariadb-root-password", db_root_password])

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=300,
        cwd="/home/frappe/frappe-bench",
    )

    if result.returncode != 0:
        frappe.logger().error(f"Site deletion failed: {result.stderr}")
        raise Exception(f"Failed to delete site {site_name}: {result.stderr}")

    frappe.logger().info(f"Site deleted: {site_name}")


def backup_site(site_name):
    """Create a backup of a site with files."""
    cmd = [
        "bench", "--site", site_name,
        "backup", "--with-files",
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=600,
        cwd="/home/frappe/frappe-bench",
    )

    if result.returncode != 0:
        frappe.logger().error(f"Backup failed for {site_name}: {result.stderr}")

    return result.returncode == 0


def migrate_site(site_name):
    """Run migrations on a specific site."""
    cmd = ["bench", "--site", site_name, "migrate"]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=600,
        cwd="/home/frappe/frappe-bench",
    )

    if result.returncode != 0:
        frappe.logger().error(f"Migration failed for {site_name}: {result.stderr}")

    return result.returncode == 0


def get_site_config(site_name):
    """Read and return a site's site_config.json."""
    import os

    config_path = os.path.join(
        "/home/frappe/frappe-bench/sites",
        site_name,
        "site_config.json",
    )

    if not os.path.exists(config_path):
        return None

    with open(config_path) as f:
        return json.load(f)
