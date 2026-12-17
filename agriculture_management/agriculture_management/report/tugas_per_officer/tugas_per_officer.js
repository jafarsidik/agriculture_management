// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.query_reports["Tugas per Officer"] = {
	filters: [
		{ fieldname: "officer", label: __("Officer"), fieldtype: "Link", options: "User" },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nRencana\nSelesai\nDibatalkan",
		},
		{ fieldname: "from_date", label: __("Dari Tanggal"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("Sampai Tanggal"), fieldtype: "Date" },
	],
};
