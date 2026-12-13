frappe.query_reports["Equipment Maintenance History"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "equipment", "label": "Equipment", "fieldtype": "Link", "options": "Farm Equipment"},
		{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": "\\nDraft\\nScheduled\\nIn Progress\\nCompleted\\nCancelled"},
		{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date"},
		{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date"}
	],
};
