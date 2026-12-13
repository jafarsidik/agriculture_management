frappe.query_reports["Surveyor Productivity"] = {
	filters: [
		{"fieldname": "surveyor", "label": "Surveyor", "fieldtype": "Link", "options": "Surveyor"},
		{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date"},
		{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date"}
	],
};
