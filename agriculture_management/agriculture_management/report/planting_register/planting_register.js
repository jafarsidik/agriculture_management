frappe.query_reports["Planting Register"] = {
	filters: [
		{"fieldname": "farm", "label": "Farm", "fieldtype": "Link", "options": "Farm"},
		{"fieldname": "farm_plot", "label": "Farm Plot", "fieldtype": "Link", "options": "Farm Plot"},
		{"fieldname": "crop", "label": "Crop", "fieldtype": "Link", "options": "Crop"},
		{"fieldname": "season", "label": "Season", "fieldtype": "Link", "options": "Crop Season"},
		{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": "\\nDraft\\nActive\\nHarvested\\nFailed\\nCancelled"},
		{"fieldname": "include_draft", "label": "Include Draft", "fieldtype": "Check"}
	],
};
