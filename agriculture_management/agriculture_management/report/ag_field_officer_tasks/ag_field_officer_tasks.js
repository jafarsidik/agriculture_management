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
			get_query: () => {
				if (!AG_FIELD_OFFICERS) return {};
				return { filters: { name: ["in", AG_FIELD_OFFICERS] } };
			},
		},
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nRencana\nSelesai\nDibatalkan" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
	],
	onload() {
		frappe.call({
			method: "agriculture_management.field_api.api.tasks.field_officer_users",
			callback: (r) => {
				AG_FIELD_OFFICERS = r.message || [];
			},
		});
	},
};
