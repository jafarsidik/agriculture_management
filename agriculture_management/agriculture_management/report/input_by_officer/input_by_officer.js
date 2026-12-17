// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Input by Officer"] = {
	filters: [
		{ fieldname: "officer", label: __("Officer"), fieldtype: "Link", options: "User" },
		{
			fieldname: "doctype",
			label: __("Doctype"),
			fieldtype: "Select",
			options:
				"\nPlant Geotag\nFarm Activity\nHarvest Record\nCrop Observation\nSoil Test\n" +
				"Plant Health Assessment\nIrrigation Log\nPest and Disease Log\nFarm Expense\n" +
				"Post Harvest Batch\nHarvest Quality Inspection\nPackaging Record\nStorage Movement\nPlanting Record",
		},
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
	],
};
