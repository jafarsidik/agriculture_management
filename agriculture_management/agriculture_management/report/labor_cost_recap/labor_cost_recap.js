// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Labor Cost Recap"] = {
		filters: [
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "worker", label: __("Worker"), fieldtype: "Link", options: "Farm Worker" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
		{ fieldname: "include_draft", label: __("Include Draft"), fieldtype: "Check", default: 0 },
	],
};
