// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

const PR_METHOD =
	"agriculture_management.agriculture_management.doctype.planting_record.planting_record.";

function _pr_set_display(frm, field, value) {
	if (!frm.fields_dict[field]) return;
	frm.doc[field] = value;
	frm.refresh_field(field);
}

function _pr_recalc_budget(frm) {
	let labor = 0;
	(frm.doc.workers || []).forEach((row) => {
		const overtime =
			(row.overtime_hours || 0) * (row.overtime_rate || row.wage_rate || 0);
		row.total_wage = (row.hours_worked || 0) * (row.wage_rate || 0) + overtime;
		labor += row.total_wage;
	});

	let input_cost = 0;
	(frm.doc.inputs || []).forEach((row) => {
		row.total_amount = (row.quantity || 0) * (row.rate || 0);
		input_cost += row.total_amount;
	});

	let equipment_cost = 0;
	(frm.doc.equipment || []).forEach((row) => {
		equipment_cost += (row.usage_cost || 0) + (row.fuel_cost || 0);
	});

	const total = labor + input_cost + equipment_cost;
	_pr_set_display(frm, "estimated_labor_cost", labor);
	_pr_set_display(frm, "estimated_input_cost", input_cost);
	_pr_set_display(frm, "estimated_equipment_cost", equipment_cost);
	_pr_set_display(frm, "estimated_total_cost", total);
	_pr_set_display(frm, "budget_remaining", (frm.doc.budget || 0) - total);
	if (frm.fields_dict.workers) frm.refresh_field("workers");
	if (frm.fields_dict.inputs) frm.refresh_field("inputs");
	if (frm.fields_dict.equipment) frm.refresh_field("equipment");
}

function _pr_money(value) {
	return frappe.format(value || 0, { fieldtype: "Currency" });
}

function _pr_esc(value) {
	return frappe.utils.escape_html(value == null ? "" : String(value));
}

function _pr_render_summary(frm, data) {
	const harvest = data.harvest || {};

	if (frm.fields_dict.harvest_html) {
		frm.fields_dict.harvest_html.$wrapper.html(
			'<table class="table table-bordered table-sm"><tbody>' +
				"<tr><td>Jumlah catatan panen</td><td class='text-right'>" +
				(harvest.count || 0) +
				"</td></tr>" +
				"<tr><td>Total hasil (Kg)</td><td class='text-right'>" +
				frappe.format(harvest.weight || 0, { fieldtype: "Float" }) +
				"</td></tr>" +
				"<tr><td>Total nilai panen</td><td class='text-right'>" +
				_pr_money(harvest.value) +
				"</td></tr>" +
				"</tbody></table>"
		);
	}

	const activity_costs = data.activity_costs || [];
	if (frm.fields_dict.activity_cost_html) {
		if (!activity_costs.length) {
			frm.fields_dict.activity_cost_html.$wrapper.html(
				'<p class="text-muted">' +
					__("Belum ada biaya aktivitas. Tautkan Aktivitas pada baris Worker, Input, Equipment, atau Farm Expense.") +
					"</p>"
			);
		} else {
			const rows = activity_costs
				.map((r) => {
					const variance = r.variance || 0;
					const varianceClass =
						variance > 0 ? "text-danger" : variance < 0 ? "text-success" : "";
					return (
						"<tr><td>" +
						_pr_esc(r.activity_name) +
						"</td><td class='text-right'>" +
						_pr_money(r.planned_cost) +
						"</td><td class='text-right'>" +
						_pr_money(r.actual_cost) +
						"</td><td class='text-right " +
						varianceClass +
						"'>" +
						_pr_money(r.variance) +
						"</td></tr>"
					);
				})
				.join("");
			frm.fields_dict.activity_cost_html.$wrapper.html(
				'<table class="table table-bordered table-sm"><thead><tr>' +
					"<th>" +
					__("Aktivitas") +
					"</th><th class='text-right'>" +
					__("Rencana") +
					"</th><th class='text-right'>" +
					__("Aktual") +
					"</th><th class='text-right'>" +
					__("Selisih") +
					"</th></tr></thead><tbody>" +
					rows +
					"</tbody></table>"
			);
		}
	}

	const remaining = data.remaining || 0;
	const realisasi_html =
		'<table class="table table-bordered table-sm"><tbody>' +
		"<tr><td>Budget</td><td class='text-right'>" +
		_pr_money(data.budget) +
		"</td></tr>" +
		"<tr><td>Total estimasi (rencana)</td><td class='text-right'>" +
		_pr_money(data.estimated_total) +
		"</td></tr>" +
		"<tr><td>Purchase Order</td><td class='text-right'>" +
		_pr_money(data.po_total) +
		"</td></tr>" +
		"<tr><td>Farm Expense</td><td class='text-right'>" +
		_pr_money(data.expense_total) +
		"</td></tr>" +
		"<tr><th>Total realisasi (PO + Expense)</th><th class='text-right'>" +
		_pr_money(data.actual_total) +
		"</th></tr>" +
		"<tr><th>Sisa budget</th><th class='text-right " +
		(remaining < 0 ? "text-danger" : "text-success") +
		"'>" +
		_pr_money(remaining) +
		"</th></tr>" +
		"</tbody></table>";
	if (frm.fields_dict.realisasi_html) {
		frm.fields_dict.realisasi_html.$wrapper.html(realisasi_html);
	}
}

function _pr_load_summary(frm) {
	if (frm.is_new()) {
		if (frm.fields_dict.realisasi_html) {
			frm.fields_dict.realisasi_html.$wrapper.html(
				'<p class="text-muted">Simpan Planting Record untuk melihat realisasi biaya.</p>'
			);
		}
		if (frm.fields_dict.harvest_html) {
			frm.fields_dict.harvest_html.$wrapper.html(
				'<p class="text-muted">Simpan Planting Record untuk melihat hasil panen.</p>'
			);
		}
		if (frm.fields_dict.activity_cost_html) {
			frm.fields_dict.activity_cost_html.$wrapper.html(
				'<p class="text-muted">Simpan Planting Record untuk melihat biaya per aktivitas.</p>'
			);
		}
		return;
	}
	frappe.call({
		method: PR_METHOD + "get_planting_summary",
		args: { planting_record: frm.doc.name },
		callback(r) {
			_pr_render_summary(frm, r.message || {});
		},
	});
}

function _pr_prefill_from_crop(frm, force) {
	if (!frm.doc.crop) {
		if (force) frappe.msgprint(__("Pilih Crop terlebih dahulu."));
		return;
	}
	if (!frm.doc.planting_date) {
		if (force)
			frappe.msgprint(
				__("Isi Tanggal Tanam dulu agar jadwal aktivitas bisa dihitung.")
			);
		return;
	}

	frappe.call({
		method: PR_METHOD + "prefill_from_crop",
		args: {
			crop: frm.doc.crop,
			planting_date: frm.doc.planting_date,
			area_planted: frm.doc.area_planted,
			assigned_officer: frm.doc.assigned_officer,
		},
		freeze: true,
		freeze_message: __("Mengambil template dari Crop..."),
		callback(r) {
			const data = r.message || {};
			const existing_activities = new Set(
				(frm.doc.activity_plan || []).map(
					(row) => `${row.activity_type}|${row.planned_date}`
				)
			);
			const existing_inputs = new Set(
				(frm.doc.inputs || []).map((row) => row.input_item)
			);
			const activities = (data.activities || []).filter(
				(row) => !existing_activities.has(`${row.activity_type}|${row.planned_date}`)
			);
			const inputs = (data.inputs || []).filter(
				(row) => !existing_inputs.has(row.input_item)
			);

			if (!activities.length && !inputs.length) {
				if (force)
					frappe.msgprint(__("Tidak ada template aktivitas/pupuk baru untuk Crop ini."));
				return;
			}

			const apply = () => {
				activities.forEach((row) => frm.add_child("activity_plan", row));
				inputs.forEach((row) => frm.add_child("inputs", row));
				_pr_recalc_budget(frm);
				frm.refresh_field("activity_plan");
				frm.refresh_field("inputs");
				frappe.show_alert({
					message: __("Ditambahkan {0} aktivitas dan {1} input dari Crop.", [
						activities.length,
						inputs.length,
					]),
					indicator: "green",
				});
			};

			if (force) {
				apply();
			} else {
				frappe.confirm(
					__("Isi otomatis {0} aktivitas dan {1} input dari data Crop?", [
						activities.length,
						inputs.length,
					]),
					apply
				);
			}
		},
	});
}

function _pr_create_purchase_orders(frm) {
	if (frm.is_new()) {
		frappe.msgprint(__("Simpan Planting Record dulu sebelum membuat Purchase Order."));
		return;
	}
	const run = () => {
		frappe.call({
			method: PR_METHOD + "make_purchase_orders",
			args: { planting_record: frm.doc.name },
			freeze: true,
			freeze_message: __("Membuat Purchase Order..."),
			callback(r) {
				const data = r.message || {};
				const created = data.created || [];
				const skipped = data.skipped || [];
				let message = created.length
					? __("Draft Purchase Order dibuat: {0}", [created.join(", ")])
					: __("Tidak ada Purchase Order yang dibuat.");
				if (skipped.length) {
					message +=
						"<br>" +
						__("Item tanpa supplier (dilewati): {0}", [
							skipped.map(_pr_esc).join(", "),
						]);
				}
				frappe.msgprint({
					title: __("Purchase Order"),
					message,
					indicator: created.length ? "green" : "orange",
				});
			},
		});
	};
	if (frm.is_dirty()) {
		frm.save().then(run);
	} else {
		run();
	}
}

frappe.ui.form.on("Activity Worker", {
	worker(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.worker) return;
		frappe.db.get_value(
			"Farm Worker",
			row.worker,
			["hourly_rate", "daily_wage_rate"],
			(r) => {
				if (!r) return;
				const rate = r.hourly_rate || r.daily_wage_rate || 0;
				frappe.model.set_value(cdt, cdn, "wage_rate", rate);
				_pr_recalc_budget(frm);
			}
		);
	},
	hours_worked(frm) {
		_pr_recalc_budget(frm);
	},
	wage_rate(frm) {
		_pr_recalc_budget(frm);
	},
	overtime_hours(frm) {
		_pr_recalc_budget(frm);
	},
	overtime_rate(frm) {
		_pr_recalc_budget(frm);
	},
	workers_remove(frm) {
		_pr_recalc_budget(frm);
	},
});

frappe.ui.form.on("Activity Input", {
	input_item(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.input_item) return;
		frappe.db.get_value(
			"Farm Input",
			row.input_item,
			["default_uom", "unit_price", "input_type"],
			(r) => {
				if (!r) return;
				frappe.model.set_value(cdt, cdn, "unit", r.default_uom || "");
				frappe.model.set_value(cdt, cdn, "rate", r.unit_price || 0);
				frappe.model.set_value(cdt, cdn, "input_type", r.input_type || "");
				_pr_recalc_budget(frm);
			}
		);
	},
	quantity(frm) {
		_pr_recalc_budget(frm);
	},
	rate(frm) {
		_pr_recalc_budget(frm);
	},
	inputs_remove(frm) {
		_pr_recalc_budget(frm);
	},
});

frappe.ui.form.on("Activity Equipment", {
	equipment(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.equipment) return;
		frappe.db.get_value("Farm Equipment", row.equipment, "usage_rate", (r) => {
			if (!r) return;
			frappe.model.set_value(cdt, cdn, "usage_rate", r.usage_rate || 0);
			_pr_recalc_equipment_row(frm, cdt, cdn);
		});
	},
	usage_hours(frm, cdt, cdn) {
		_pr_recalc_equipment_row(frm, cdt, cdn);
	},
	usage_rate(frm, cdt, cdn) {
		_pr_recalc_equipment_row(frm, cdt, cdn);
	},
	usage_cost(frm) {
		_pr_recalc_budget(frm);
	},
	fuel_cost(frm) {
		_pr_recalc_budget(frm);
	},
	equipment_remove(frm) {
		_pr_recalc_budget(frm);
	},
});

function _pr_recalc_equipment_row(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	const usage_cost = (row.usage_hours || 0) * (row.usage_rate || 0);
	frappe.model.set_value(cdt, cdn, "usage_cost", usage_cost);
	_pr_recalc_budget(frm);
}

frappe.ui.form.on("Planting Record", {
	setup(frm) {
		frm.set_query("farm_plot", () => ({
			filters: { farm: frm.doc.farm, plot_status: "Available" },
		}));
		frm.set_query("season", () => ({ filters: { farm: frm.doc.farm } }));
		frappe.call({
			method: "agriculture_management.field_api.api.tasks.field_officer_users",
			callback(r) {
				const users = (r && r.message) || [];
				if (users.length) {
					frm.set_query("assigned_officer", () => ({
						filters: { name: ["in", users] },
					}));
				}
			},
		});
	},

	farm(frm) {
		frm.set_value("farm_plot", null);
		frm.set_value("season", null);
	},

	farm_plot(frm) {
		if (!frm.doc.farm_plot) return;
		frappe.db.get_value("Farm Plot", frm.doc.farm_plot, "area", (r) => {
			if (r && r.area) frm.set_value("area_planted", r.area);
		});
	},

	crop(frm) {
		frm.trigger("calc_expected_harvest");
		frm.trigger("calc_estimated_yield");
		if (!(frm.doc.activity_plan || []).length) {
			_pr_prefill_from_crop(frm, false);
		}
	},

	planting_date(frm) {
		frm.trigger("calc_expected_harvest");
		if (frm.doc.crop && !(frm.doc.activity_plan || []).length) {
			_pr_prefill_from_crop(frm, false);
		}
	},

	area_planted(frm) {
		frm.trigger("calc_estimated_yield");
	},

	budget(frm) {
		_pr_recalc_budget(frm);
	},

	calc_expected_harvest(frm) {
		if (!frm.doc.planting_date || !frm.doc.crop) return;
		frappe.db.get_value("Crop", frm.doc.crop, "growth_duration", (r) => {
			if (r && r.growth_duration) {
				const expected = frappe.datetime.add_days(
					frm.doc.planting_date,
					r.growth_duration
				);
				if (expected !== frm.doc.expected_harvest) {
					frm.set_value("expected_harvest", expected);
				}
			}
		});
	},

	calc_estimated_yield(frm) {
		if (!frm.doc.crop || !frm.doc.area_planted) return;
		frappe.db.get_value("Crop", frm.doc.crop, "expected_yield", (r) => {
			if (r && r.expected_yield) {
				const expected = r.expected_yield * frm.doc.area_planted;
				if (expected && expected !== frm.doc.estimated_yield) {
					frm.set_value("estimated_yield", expected);
				}
			}
		});
	},

	refresh(frm) {
		_pr_recalc_budget(frm);
		if (frm.doc.area_planted && frm.doc.crop && !frm.doc.estimated_yield) {
			frm.trigger("calc_estimated_yield");
		}
		_pr_load_summary(frm);

		if (frm.doc.docstatus === 0) {
			frm.add_custom_button(
				__("Isi dari Tanaman"),
				() => _pr_prefill_from_crop(frm, true),
				__("Rencana")
			);
		}

		if (!frm.is_new()) {
			frm.add_custom_button(
				__("Lihat Hasil Panen"),
				() => {
					frappe.route_options = { planting_record: frm.doc.name };
					frappe.set_route("List", "Harvest Record");
				},
				__("Rencana")
			);
		}

		if (!frm.is_new() && frm.doc.docstatus !== 2) {
			frm.add_custom_button(
				__("Buat Purchase Order"),
				() => _pr_create_purchase_orders(frm),
				__("Pembelian")
			);
			frm.add_custom_button(
				__("Lihat Purchase Order"),
				() => {
					frappe.route_options = { planting_record: frm.doc.name };
					frappe.set_route("List", "Farm Purchase Order");
				},
				__("Pembelian")
			);
			frm.add_custom_button(
				__("Refresh Realisasi"),
				() => _pr_load_summary(frm),
				__("Pembelian")
			);
		}
	},
});