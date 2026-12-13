frappe.query_reports["Crop Season Progress"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": "\\nPlanned\\nActive\\nCompleted"}
	],
};
