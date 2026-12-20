// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

// Tautan ke Planting Record: filter per farm dan isi farm/season otomatis.
frappe.ui.form.on("Farm Expense", {
	setup(frm) {
		frm.set_query("planting_record", () => ({
			filters: frm.doc.farm ? { farm: frm.doc.farm } : {},
		}));
	},
	planting_record(frm) {
		if (!frm.doc.planting_record) return;
		frappe.db.get_value(
			"Planting Record",
			frm.doc.planting_record,
			["farm", "season"],
			(r) => {
				if (!r) return;
				if (r.farm) frm.set_value("farm", r.farm);
				if (r.season) frm.set_value("season", r.season);
			}
		);
	},
});