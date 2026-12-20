// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.ui.form.on("Crop Season", {
	start_date(frm) {
		if (frm.doc.start_date) {
			frm.set_value("year", frappe.datetime.str_to_obj(frm.doc.start_date).getFullYear());
		}
	},
});