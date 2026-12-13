// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Farm Profitability"] = {
	filters: [
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "season", label: __("Season"), fieldtype: "Link", options: "Crop Season" },
		{ fieldname: "crop", label: __("Crop"), fieldtype: "Link", options: "Crop" },
		{ fieldname: "farm_plot", label: __("Farm Plot"), fieldtype: "Link", options: "Farm Plot" },
		{ fieldname: "include_draft", label: __("Include Draft"), fieldtype: "Check", default: 1 },
	],
};