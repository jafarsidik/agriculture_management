// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Harvest Summary Report"] = {
	filters: [
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "season", label: __("Season"), fieldtype: "Link", options: "Crop Season" },
		{ fieldname: "crop", label: __("Crop"), fieldtype: "Link", options: "Crop" },
		{ fieldname: "farm_plot", label: __("Farm Plot"), fieldtype: "Link", options: "Farm Plot" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nDraft\nSubmitted\nAvailable\nSold\nWaste" },
		{ fieldname: "include_draft", label: __("Include Draft"), fieldtype: "Check", default: 1 },
	],
};