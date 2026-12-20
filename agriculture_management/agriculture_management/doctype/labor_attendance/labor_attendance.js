// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.ui.form.on("Labor Attendance", {
	worker(frm) {
		if (!frm.doc.worker) return;
		frappe.db.get_value(
			"Farm Worker",
			frm.doc.worker,
			["daily_wage_rate", "assigned_farm"],
			(r) => {
				if (!r) return;
				frm.set_value("daily_wage_rate", r.daily_wage_rate || 0);
				if (!frm.doc.farm && r.assigned_farm) {
					frm.set_value("farm", r.assigned_farm);
				}
				_calc_wage(frm);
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