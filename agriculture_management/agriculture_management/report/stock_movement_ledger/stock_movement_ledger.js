frappe.query_reports["Stock Movement Ledger"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "input_item", "label": "Input Item", "fieldtype": "Link", "options": "Farm Input"},
		{"fieldname": "transaction_type", "label": "Type", "fieldtype": "Select", "options": "\\nIn (Purchase)\\nIn (Transfer)\\nOut (Activity)\\nOut (Disposal)\\nAdjustment"},
		{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date"},
		{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date"}
	],
};
