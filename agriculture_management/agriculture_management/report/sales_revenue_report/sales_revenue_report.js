// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Sales Revenue Report"] = {
	filters: [
		{ fieldname: "farm", label: __("Farm"), fieldtype: "Link", options: "Farm" },
		{ fieldname: "season", label: __("Season"), fieldtype: "Link", options: "Crop Season" },
		{ fieldname: "crop", label: __("Crop"), fieldtype: "Link", options: "Crop" },
		{ fieldname: "customer", label: __("Customer"), fieldtype: "Link", options: "Customer" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
		{ fieldname: "payment_status", label: __("Payment"), fieldtype: "Select", options: "\nUnpaid\nPartial\nPaid" },
		{ fieldname: "include_draft", label: __("Include Draft"), fieldtype: "Check", default: 1 },
	],
};