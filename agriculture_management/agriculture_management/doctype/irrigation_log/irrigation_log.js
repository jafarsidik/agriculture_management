// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Irrigation Log", {
// 	refresh(frm) {

// 	},
// });


// Link filters: planting_record of the chosen plot
frappe.ui.form.on("Irrigation Log", {
	setup(frm) {
		frm.set_query("planting_record", () => ({ filters: { farm_plot: frm.doc.farm_plot } }));
	},
	farm_plot(frm) {
		frm.set_value("planting_record", null);
	},
});
