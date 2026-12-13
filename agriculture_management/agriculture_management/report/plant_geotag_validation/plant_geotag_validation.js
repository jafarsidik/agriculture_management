frappe.query_reports["Plant Geotag Validation"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "crop", "label": "Crop", "fieldtype": "Link", "options": "Crop"},
		{"fieldname": "status_validasi", "label": "Validation", "fieldtype": "Select", "options": "\\nPerlu Review\\nDisetujui\\nDitolak"}
	],
};
