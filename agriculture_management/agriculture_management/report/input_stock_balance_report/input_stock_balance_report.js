// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Input Stock Balance Report"] = {
		filters: [
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "stock_status", label: __("Stock Status"), fieldtype: "Select", options: "\nNormal\nLow\nOut of Stock" },
	],
};
