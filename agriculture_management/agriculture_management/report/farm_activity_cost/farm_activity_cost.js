// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Farm Activity Cost"] = {
		filters: [
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "farm_plot", label: __("Farm Plot"), fieldtype: "Link", options: "Farm Plot" },
		{ fieldname: "activity_type", label: __("Activity Type"), fieldtype: "Link", options: "Farm Activity Type" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
		{ fieldname: "include_draft", label: __("Include Draft"), fieldtype: "Check", default: 0 },
	],
};
