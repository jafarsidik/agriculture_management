frappe.query_reports["Cost per Ha Kg Trend"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "crop", "label": "Crop", "fieldtype": "Link", "options": "Crop"},
		{"fieldname": "include_draft", "label": "Include Draft", "fieldtype": "Check"}
	],
};
