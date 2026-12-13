frappe.query_reports["Budget vs Actual"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "include_draft", "label": "Include Draft", "fieldtype": "Check"}
	],
};
