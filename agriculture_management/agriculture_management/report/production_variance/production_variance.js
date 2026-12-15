// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Production Variance"] = {
	filters: [
		{
			fieldname: "production_plan",
			label: __("Production Plan"),
			fieldtype: "Link",
			options: "Production Plan",
		},
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "season", label: __("Season"), fieldtype: "Link", options: "Crop Season" },
		{ fieldname: "crop", label: __("Crop"), fieldtype: "Link", options: "Crop" },
		{ fieldname: "farm_plot", label: __("Farm Plot"), fieldtype: "Link", options: "Farm Plot" },
		{ fieldname: "from_date", label: __("Harvest From"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("Harvest To"), fieldtype: "Date" },
		{
			fieldname: "status",
			label: __("Plan Status"),
			fieldtype: "Select",
			options: "\nDraft\nApproved\nCompleted",
		},
	],
};