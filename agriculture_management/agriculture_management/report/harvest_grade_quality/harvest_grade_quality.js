frappe.query_reports["Harvest Grade Quality"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "crop", "label": "Crop", "fieldtype": "Link", "options": "Crop"},
		{"fieldname": "season", "label": "Season", "fieldtype": "Link", "options": "Crop Season"},
		{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date"},
		{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date"},
		{"fieldname": "include_draft", "label": "Include Draft", "fieldtype": "Check"}
	],
};
