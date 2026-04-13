frappe.ui.form.on("SaaS Tenant", {
  refresh: function (frm) {
    // Status-dependent actions
    if (frm.doc.status === "Active") {
      frm.add_custom_button(__("Suspend"), function () {
        frappe.confirm(
          __("Are you sure you want to suspend this tenant?"),
          function () {
            frappe.call({
              method: "saas_manager.api.tenant.suspend_tenant",
              args: { tenant: frm.doc.name },
              callback: function () {
                frm.reload_doc();
              },
            });
          }
        );
      });

      frm.add_custom_button(__("Open Site"), function () {
        window.open("https://" + frm.doc.site_name, "_blank");
      });
    }

    if (frm.doc.status === "Suspended") {
      frm.add_custom_button(__("Reactivate"), function () {
        frappe.call({
          method: "saas_manager.api.tenant.reactivate_tenant",
          args: { tenant: frm.doc.name },
          callback: function () {
            frm.reload_doc();
          },
        });
      });
    }

    // Color-code the status indicator
    var status_colors = {
      Pending: "orange",
      Provisioning: "blue",
      Active: "green",
      Suspended: "red",
      Cancelled: "grey",
      Failed: "red",
      Deleted: "grey",
    };
    var color = status_colors[frm.doc.status] || "grey";
    frm.page.set_indicator(__(frm.doc.status), color);
  },

  subdomain: function (frm) {
    // Auto-lowercase the subdomain as user types
    if (frm.doc.subdomain) {
      frm.set_value(
        "subdomain",
        frm.doc.subdomain.toLowerCase().replace(/[^a-z0-9-]/g, "")
      );
    }
  },
});
