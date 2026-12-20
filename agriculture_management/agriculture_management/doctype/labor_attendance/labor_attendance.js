// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.ui.form.on("Labor Attendance", {
	setup(frm) {
		frm.set_query("planting_record", () => ({
			filters: {
				farm: frm.doc.farm,
				docstatus: ["!=", 2],
				status: "Active",
			},
		}));
	},

	worker(frm) {
		if (!frm.doc.worker) return;
		frappe.db.get_value(
			"Farm Worker",
			frm.doc.worker,
			["daily_wage_rate", "assigned_farm"],
			(r) => {
				if (!r) return;
				frm.set_value("daily_wage_rate", r.daily_wage_rate || 0);
				if (r.assigned_farm) {
					frm.set_value("farm", r.assigned_farm);
				}
				_auto_pick_planting(frm);
			}
		);
	},

	farm(frm) {
		_auto_pick_planting(frm);
	},

	planting_record(frm) {
		if (!frm.doc.planting_record) return;
		frappe.db.get_value(
			"Planting Record",
			frm.doc.planting_record,
			["farm"],
			(r) => {
				if (r && r.farm && r.farm !== frm.doc.farm) {
					frm.set_value("farm", r.farm);
				}
				_auto_pick_planting(frm);
			}
		);
	},

	status(frm) {
		if (frm.doc.status === "Absent") {
			frm.set_value("days_worked", 0);
		} else if (frm.doc.status === "Half Day" && !frm.doc.days_worked) {
			frm.set_value("days_worked", 0.5);
		}
		_calc_wage(frm);
	},

	days_worked(frm) {
		_calc_wage(frm);
	},

	daily_wage_rate(frm) {
		_calc_wage(frm);
	},
});

function _calc_wage(frm) {
	const days = frm.doc.status === "Absent" ? 0 : frm.doc.days_worked || 0;
	frm.set_value("total_wage", days * (frm.doc.daily_wage_rate || 0));
}

function _auto_pick_planting(frm) {
	if (!frm.doc.farm) return;
	frappe.db
		.get_list("Planting Record", {
			filters: {
				farm: frm.doc.farm,
				docstatus: ["!=", 2],
				status: "Active",
			},
			fields: ["name"],
			limit: 2,
		})
		.then((rows) => {
			const current = frm.doc.planting_record;
			if (!rows.length) {
				if (current) frm.set_value("planting_record", null);
				frappe.show_alert({
					message: __("Tidak ada Planting Record aktif untuk farm ini. Absensi tidak bisa dibuat."),
					indicator: "orange",
				});
				return;
			}
			if (rows.length === 1) {
				if (current !== rows[0].name) {
					frm.set_value("planting_record", rows[0].name);
				}
				return;
			}
			// Lebih dari satu planting aktif: biarkan user memilih.
			if (current && !rows.some((row) => row.name === current)) {
				frm.set_value("planting_record", null);
			}
		});
}