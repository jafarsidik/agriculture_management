frappe.query_reports["Cost Breakdown Analysis"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "season", "label": "Season", "fieldtype": "Link", "options": "Crop Season"},
		{"fieldname": "include_draft", "label": "Include Draft", "fieldtype": "Check"}
	],
};
