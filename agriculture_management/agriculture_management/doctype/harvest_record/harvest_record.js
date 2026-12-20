// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.ui.form.on("Harvest Line", {
	gross_weight(frm, cdt, cdn) {
		_recalc_line(frm, cdt, cdn);
	},
	tare_weight(frm, cdt, cdn) {
		_recalc_line(frm, cdt, cdn);
	},
	market_price(frm, cdt, cdn) {
		_recalc_line(frm, cdt, cdn);
	},
	harvest_lines_remove(frm) {
		_recalc_harvest_totals(frm);
	},
});

function _recalc_line(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	const net = (row.gross_weight || 0) - (row.tare_weight || 0);
	frappe.model.set_value(cdt, cdn, "net_weight", net);
	frappe.model.set_value(cdt, cdn, "total_value", net * (row.market_price || 0));
	_recalc_harvest_totals(frm);
}

function _recalc_harvest_totals(frm) {
	let gross = 0;
	let net = 0;
	let val = 0;
	(frm.doc.harvest_lines || []).forEach((row) => {
		gross += row.gross_weight || 0;
		net += row.net_weight || 0;
		val += row.total_value || 0;
	});
	frm.set_value("total_gross_weight", gross);
	frm.set_value("total_net_weight", net);
	frm.set_value("total_value", val);

	const estimated = frm.doc.estimated_yield || 0;
	if (estimated > 0) {
		frm.set_value("yield_variance", (((net - estimated) / estimated) * 100).toFixed(2));
	}
}

// Pilih Planting Record → isi farm/plot/crop/season/estimasi + satuan dari Crop.
// Jangan memasang handler farm/farm_plot yang mengosongkan planting_record:
// field farm/plot di sini read-only dan berasal dari planting_record.
frappe.ui.form.on("Harvest Record", {
	planting_record(frm) {
		if (!frm.doc.planting_record) return;
		frappe.db.get_value(
			"Planting Record",
			frm.doc.planting_record,
			["farm", "farm_plot", "crop", "season", "estimated_yield"],
			(r) => {
				if (!r) return;
				frm.set_value({
					farm: r.farm,
					farm_plot: r.farm_plot,
					crop: r.crop,
					season: r.season,
					estimated_yield: r.estimated_yield,
				});
				if (r.crop) {
					frappe.db.get_value("Crop", r.crop, "yield_unit", (crop) => {
						if (crop && crop.yield_unit) {
							frm.set_value("yield_unit", crop.yield_unit);
						}
					});
				}
			}
		);
	},
});