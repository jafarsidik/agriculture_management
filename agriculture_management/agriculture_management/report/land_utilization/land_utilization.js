frappe.query_reports["Land Utilization"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "plot_status", "label": "Plot Status", "fieldtype": "Select", "options": "\\nAvailable\\nPlanted\\nFallow\\nUnder Maintenance\\nActive"}
	],
};
