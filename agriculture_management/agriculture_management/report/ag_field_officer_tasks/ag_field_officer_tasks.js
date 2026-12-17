// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

let AG_FIELD_OFFICERS = null;

frappe.query_reports["AG Field Officer Tasks"] = {
	filters: [
		{
			fieldname: "officer",
			label: __("Officer (AG Field Officer)"),
			fieldtype: "Link",
			options: "User",
			get_query: () => field_officer_filter(),
		},
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nRencana\nSelesai\nDibatalkan" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
	],
	onload(report) {
		frappe.call({
			method: "agriculture_management.field_api.api.tasks.field_officer_users",
			callback: (r) => {
				AG_FIELD_OFFICERS = r.message || [];
			},
		});
		report.page.add_inner_button(__("Buat Tugas"), () => open_create_task_dialog(report));
	},
};

function field_officer_filter() {
	if (!AG_FIELD_OFFICERS) return {};
	return { filters: { name: ["in", AG_FIELD_OFFICERS] } };
}

function open_create_task_dialog(report) {
	const d = new frappe.ui.Dialog({
		title: __("Buat Tugas"),
		fields: [
			{
				fieldname: "assigned_to",
				fieldtype: "Link",
				options: "User",
				label: __("Field Officer"),
				reqd: 1,
				get_query: () => field_officer_filter(),
			},
			{ fieldname: "farm", fieldtype: "Link", options: "Farm", label: __("Farm"), reqd: 1 },
			{
				fieldname: "farm_plot",
				fieldtype: "Link",
				options: "Farm Plot",
				label: __("Plot"),
				reqd: 1,
				get_query: () => ({ filters: { farm: d.get_value("farm") } }),
			},
			{ fieldname: "activity_type", fieldtype: "Link", options: "Farm Activity Type", label: __("Activity"), reqd: 1 },
			{
				fieldname: "planned_date",
				fieldtype: "Date",
				label: __("Planned Date"),
				reqd: 1,
				default: frappe.datetime.get_today(),
			},
			{
				fieldname: "priority",
				fieldtype: "Select",
				options: "Rendah\nNormal\nTinggi",
				default: "Normal",
				label: __("Priority"),
			},
			{ fieldname: "notes", fieldtype: "Small Text", label: __("Notes") },
		],
		primary_action_label: __("Simpan"),
		primary_action(values) {
			frappe.call({
				method: "frappe.client.insert",
				args: {
					doc: {
						doctype: "Rencana Kegiatan",
						status: "Rencana",
						...values,
					},
				},
				callback(r) {
					if (r.message) {
						d.hide();
						frappe.show_alert({ message: __("Tugas dibuat"), indicator: "green" });
						report.refresh();
					}
				},
			});
		},
	});
	d.show();
}
