// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.listview_settings["AG Field Officer"] = {
	onload(listview) {
		listview.page.add_inner_button(__("Sinkron dari Employee"), () => {
			frappe.call({
				method: "agriculture_management.employee_hooks.resync_field_officers",
				callback(r) {
					if (r.message) {
						frappe.show_alert({
							message: __("Tersinkron: {0} Employee", [r.message.synced]),
							indicator: "green",
						});
						listview.refresh();
					}
				},
			});
		});
	},
};
