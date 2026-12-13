frappe.query_reports["Equipment Utilization"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "category", "label": "Category", "fieldtype": "Link", "options": "Equipment Category"},
		{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": "\\nAvailable\\nIn Use\\nMaintenance\\nRetired"}
	],
};
