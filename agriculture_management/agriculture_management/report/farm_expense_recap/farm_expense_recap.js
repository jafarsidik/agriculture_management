// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Farm Expense Recap"] = {
		filters: [
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "season", label: __("Season"), fieldtype: "Link", options: "Crop Season" },
		{ fieldname: "expense_category", label: __("Category"), fieldtype: "Select", options: "\nLand Rent\nElectricity\nWater Fee\nTax\nInsurance\nTransport\nMiscellaneous" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
		{ fieldname: "include_draft", label: __("Include Draft"), fieldtype: "Check", default: 0 },
	],
};
