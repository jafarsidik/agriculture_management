// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

// Link filters: season of the chosen farm
frappe.ui.form.on("Production Plan", {
	setup(frm) {
		frm.set_query("season", () => ({ filters: { farm: frm.doc.farm } }));
	},
});
