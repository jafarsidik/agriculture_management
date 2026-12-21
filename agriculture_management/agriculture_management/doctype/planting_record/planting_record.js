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
					__("Belum ada biaya aktivitas. Klik Catat Biaya pada baris aktivitas.") +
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

function _pr_open_activity_cost_dialog(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	if (frm.is_new()) {
		frappe.msgprint(__("Simpan Planting Record dulu sebelum mencatat biaya aktivitas."));
		return;
	}
	if (frm.doc.docstatus === 2) {
		frappe.msgprint(__("Planting Record yang dibatalkan tidak bisa diberi biaya."));
		return;
	}
	if (!row || !row.activity_type) {
		frappe.msgprint(__("Pilih Jenis Kegiatan dulu."));
		return;
	}

	frappe.db.get_value("Farm Activity Type", row.activity_type, "activity_name", (r) => {
		const activity_label = (r && r.activity_name) || row.activity_type;
		let dialog;
		let input_type = "";
		const warn = (message) =>
			frappe.msgprint({ message, indicator: "orange" });

		const update_preview = () => {
			if (!dialog) return;
			const cost_type = dialog.get_value("cost_type") || "Tenaga Kerja";
			const num = (field) => flt(dialog.get_value(field) || 0);
			let total = 0;
			if (cost_type === "Tenaga Kerja") {
				total = num("worker_hours") * num("worker_rate");
			} else if (cost_type === "Input") {
				total = num("input_qty") * num("input_rate");
			} else if (cost_type === "Alat") {
				total = num("equipment_hours") * num("equipment_rate") + num("fuel_cost");
			} else {
				total = num("amount");
			}
			if (dialog.fields_dict.total_preview) {
				dialog.fields_dict.total_preview.$wrapper.html(
					'<div class="text-muted" style="padding-top:8px">' +
						__("Total") +
						": <b>" +
						_pr_esc(_pr_money(total)) +
						"</b></div>"
				);
			}
		};

		const fields = [
			{
				fieldtype: "HTML",
				fieldname: "activity_info",
				options:
					'<div class="text-muted" style="margin-bottom:8px">' +
					__("Aktivitas") +
					": <b>" +
					_pr_esc(activity_label) +
					"</b>" +
					(row.planned_date ? " · " + _pr_esc(row.planned_date) : "") +
					"</div>",
			},
			{
				fieldname: "cost_type",
				fieldtype: "Select",
				label: __("Jenis Biaya"),
				options: "Tenaga Kerja\nInput\nAlat\nKontraktor & Lainnya",
				default: "Tenaga Kerja",
				reqd: 1,
				onchange: update_preview,
			},
			{
				fieldname: "worker",
				fieldtype: "Link",
				label: __("Worker"),
				options: "Farm Worker",
				depends_on: "eval:doc.cost_type=='Tenaga Kerja'",
				onchange() {
					const worker = dialog.get_value("worker");
					if (!worker) return;
					frappe.db.get_value(
						"Farm Worker",
						worker,
						["hourly_rate", "daily_wage_rate"],
						(res) => {
							if (!res) return;
							dialog
								.set_value(
									"worker_rate",
									res.hourly_rate || res.daily_wage_rate || 0
								)
								.then(update_preview);
						}
					);
				},
			},
			{
				fieldname: "worker_hours",
				fieldtype: "Float",
				label: __("Jam Kerja"),
				default: 1,
				depends_on: "eval:doc.cost_type=='Tenaga Kerja'",
				onchange: update_preview,
			},
			{
				fieldname: "worker_rate",
				fieldtype: "Currency",
				label: __("Upah / Jam"),
				depends_on: "eval:doc.cost_type=='Tenaga Kerja'",
				onchange: update_preview,
			},
			{
				fieldname: "input_item",
				fieldtype: "Link",
				label: __("Input Item"),
				options: "Farm Input",
				depends_on: "eval:doc.cost_type=='Input'",
				onchange() {
					const input_item = dialog.get_value("input_item");
					if (!input_item) return;
					frappe.db.get_value(
						"Farm Input",
						input_item,
						["default_uom", "unit_price", "input_type"],
						(res) => {
							if (!res) return;
							input_type = res.input_type || "";
							Promise.all([
								dialog.set_value("input_unit", res.default_uom || ""),
								dialog.set_value("input_rate", res.unit_price || 0),
							]).then(update_preview);
						}
					);
				},
			},
			{
				fieldname: "input_qty",
				fieldtype: "Float",
				label: __("Jumlah"),
				default: 1,
				depends_on: "eval:doc.cost_type=='Input'",
				onchange: update_preview,
			},
			{
				fieldname: "input_unit",
				fieldtype: "Link",
				label: __("Satuan"),
				options: "UOM",
				depends_on: "eval:doc.cost_type=='Input'",
			},
			{
				fieldname: "input_rate",
				fieldtype: "Currency",
				label: __("Harga Satuan"),
				depends_on: "eval:doc.cost_type=='Input'",
				onchange: update_preview,
			},
			{
				fieldname: "equipment",
				fieldtype: "Link",
				label: __("Alat"),
				options: "Farm Equipment",
				depends_on: "eval:doc.cost_type=='Alat'",
				onchange() {
					const equipment = dialog.get_value("equipment");
					if (!equipment) return;
					frappe.db.get_value(
						"Farm Equipment",
						equipment,
						"usage_rate",
						(res) => {
							if (!res) return;
							dialog
								.set_value("equipment_rate", res.usage_rate || 0)
								.then(update_preview);
						}
					);
				},
			},
			{
				fieldname: "equipment_hours",
				fieldtype: "Float",
				label: __("Jam Pakai"),
				default: 1,
				depends_on: "eval:doc.cost_type=='Alat'",
				onchange: update_preview,
			},
			{
				fieldname: "equipment_rate",
				fieldtype: "Currency",
				label: __("Biaya / Jam"),
				depends_on: "eval:doc.cost_type=='Alat'",
				onchange: update_preview,
			},
			{
				fieldname: "fuel_cost",
				fieldtype: "Currency",
				label: __("Biaya BBM (opsional)"),
				depends_on: "eval:doc.cost_type=='Alat'",
				onchange: update_preview,
			},
			{
				fieldname: "expense_date",
				fieldtype: "Date",
				label: __("Tanggal Biaya"),
				default: "today",
				depends_on: "eval:doc.cost_type=='Kontraktor & Lainnya'",
			},
			{
				fieldname: "expense_category",
				fieldtype: "Select",
				label: __("Kategori Biaya"),
				options:
					"Land Rent\nElectricity\nWater Fee\nTax\nInsurance\nTransport\nMiscellaneous",
				default: "Miscellaneous",
				depends_on: "eval:doc.cost_type=='Kontraktor & Lainnya'",
			},
			{
				fieldname: "description",
				fieldtype: "Small Text",
				label: __("Keterangan"),
				depends_on: "eval:doc.cost_type=='Kontraktor & Lainnya'",
			},
			{
				fieldname: "amount",
				fieldtype: "Currency",
				label: __("Jumlah Biaya"),
				depends_on: "eval:doc.cost_type=='Kontraktor & Lainnya'",
				onchange: update_preview,
			},
			{ fieldtype: "HTML", fieldname: "total_preview" },
		];

		dialog = new frappe.ui.Dialog({
			title: __("Catat Biaya: {0}", [activity_label]),
			fields,
			primary_action_label: __("Simpan Biaya"),
			primary_action() {
				const cost_type = dialog.get_value("cost_type");
				if (cost_type === "Tenaga Kerja") {
					const worker = dialog.get_value("worker");
					const hours = flt(dialog.get_value("worker_hours"));
					const rate = flt(dialog.get_value("worker_rate"));
					if (!worker) return warn(__("Pilih Worker dulu."));
					if (hours <= 0) return warn(__("Jam kerja harus lebih dari 0."));
					frm.add_child("workers", {
						activity_type: row.activity_type,
						worker,
						role: "General",
						hours_worked: hours,
						wage_rate: rate,
					});
					_pr_recalc_budget(frm);
					frm.refresh_field("workers");
				} else if (cost_type === "Input") {
					const input_item = dialog.get_value("input_item");
					const qty = flt(dialog.get_value("input_qty"));
					const unit = dialog.get_value("input_unit");
					const rate = flt(dialog.get_value("input_rate"));
					if (!input_item) return warn(__("Pilih Input Item dulu."));
					if (qty <= 0) return warn(__("Jumlah harus lebih dari 0."));
					if (!unit) return warn(__("Satuan wajib diisi."));
					frm.add_child("inputs", {
						activity_type: row.activity_type,
						input_item,
						input_type,
						quantity: qty,
						unit,
						rate,
					});
					_pr_recalc_budget(frm);
					frm.refresh_field("inputs");
				} else if (cost_type === "Alat") {
					const equipment = dialog.get_value("equipment");
					const hours = flt(dialog.get_value("equipment_hours"));
					const rate = flt(dialog.get_value("equipment_rate"));
					if (!equipment) return warn(__("Pilih Alat dulu."));
					if (hours <= 0) return warn(__("Jam pakai harus lebih dari 0."));
					frm.add_child("equipment", {
						activity_type: row.activity_type,
						equipment,
						usage_hours: hours,
						usage_rate: rate,
						usage_cost: hours * rate,
						fuel_cost: flt(dialog.get_value("fuel_cost")),
					});
					_pr_recalc_budget(frm);
					frm.refresh_field("equipment");
				} else {
					const amount = flt(dialog.get_value("amount"));
					const description = (dialog.get_value("description") || "").trim();
					if (amount <= 0) return warn(__("Jumlah biaya harus lebih dari 0."));
					if (!description) return warn(__("Keterangan wajib diisi."));
					frappe.call({
						method: PR_METHOD + "create_activity_expense",
						args: {
							planting_record: frm.doc.name,
							activity_type: row.activity_type,
							expense_category: dialog.get_value("expense_category"),
							expense_date: dialog.get_value("expense_date"),
							description,
							amount,
						},
						freeze: true,
						callback(res) {
							const data = res.message || {};
							dialog.hide();
							frappe.show_alert({
								message: __("Draft Farm Expense dibuat: {0}", [data.name || ""]),
								indicator: "green",
							});
							_pr_load_summary(frm);
						},
					});
					return;
				}
				dialog.hide();
				const save = frm.doc.docstatus === 1 ? frm.save("Update") : frm.save();
				save.then(() => {
					frappe.show_alert({
						message: __("Biaya aktivitas disimpan."),
						indicator: "green",
					});
					_pr_load_summary(frm);
				});
			},
		});
		dialog.show();
		update_preview();
	});
}

frappe.ui.form.on("Planting Activity", {
	cost_btn(frm, cdt, cdn) {
		_pr_open_activity_cost_dialog(frm, cdt, cdn);
	},
});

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