// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Rencana Kegiatan", {
// 	refresh(frm) {

// 	},
// });


// Link filters: farm -> plot -> planting_record
frappe.ui.form.on("Rencana Kegiatan", {
	setup(frm) {
		frm.set_query("farm_plot", () => ({ filters: { farm: frm.doc.farm } }));
		frm.set_query("planting_record", () => ({ filters: { farm_plot: frm.doc.farm_plot } }));
	},
	farm(frm) {
		frm.set_value("farm_plot", null);
		frm.set_value("planting_record", null);
	},
	farm_plot(frm) {
		frm.set_value("planting_record", null);
	},
});
