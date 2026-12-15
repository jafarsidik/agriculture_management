// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Product Traceability"] = {
	filters: [
		{
			fieldname: "post_harvest_batch",
			label: __("Post Harvest Batch"),
			fieldtype: "Link",
			options: "Post Harvest Batch",
		},
		{ fieldname: "trace_code", label: __("Trace Code"), fieldtype: "Data" },
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "crop", label: __("Crop"), fieldtype: "Link", options: "Crop" },
		{ fieldname: "from_date", label: __("Harvest From"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("Harvest To"), fieldtype: "Date" },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nDraft\nAvailable\nReserved\nPackaged\nSold\nExpired",
		},
	],
};