frappe.query_reports["AR Payment Status"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "payment_status", "label": "Payment", "fieldtype": "Select", "options": "\\nUnpaid\\nPartial\\nPaid"},
		{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date"},
		{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date"},
		{"fieldname": "include_draft", "label": "Include Draft", "fieldtype": "Check"}
	],
};
