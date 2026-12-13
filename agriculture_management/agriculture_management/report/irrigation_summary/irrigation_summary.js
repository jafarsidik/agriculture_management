frappe.query_reports["Irrigation Summary"] = {
	filters: [
		{"fieldname": "farm_plot", "label": "Farm Plot", "fieldtype": "Link", "options": "Farm Plot"},
		{"fieldname": "method", "label": "Method", "fieldtype": "Select", "options": "\\nDrip\\nFlood\\nSprinkler\\nManual"},
		{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date"},
		{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date"}
	],
};
