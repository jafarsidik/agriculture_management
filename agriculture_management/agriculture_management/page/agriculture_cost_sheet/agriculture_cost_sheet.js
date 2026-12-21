// Copyright (c) 2026, Jafar Sidik and contributors
// Farm Cost Sheet Desk Page — kalkulasi langsung dari Planting Record & dokumen sumber.

frappe.pages["agriculture-cost-sheet"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Farm Cost Sheet"),
		single_column: true,
	});

	const state = {
		farms: [],
		plots: [],
		plantings: [],
		seasons: [],
	};

	const $body = $(`<div style="padding:12px"></div>`).appendTo(page.body);
	$body.html(`
		<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end;margin-bottom:12px">
			<div><label class="small text-muted">${__("Farm")}</label>
				<select id="cs-farm" class="form-control input-sm"><option value="">${__("Semua Farm")}</option></select></div>
			<div><label class="small text-muted">${__("Farm Plot")}</label>
				<select id="cs-plot" class="form-control input-sm"><option value="">${__("Semua Plot")}</option></select></div>
			<div><label class="small text-muted">${__("Planting Record")}</label>
				<select id="cs-planting" class="form-control input-sm"><option value="">${__("Semua Planting")}</option></select></div>
			<div><label class="small text-muted">${__("Season")}</label>
				<select id="cs-season" class="form-control input-sm"><option value="">${__("Semua Season")}</option></select></div>
			<div><label class="small text-muted">&nbsp;</label><br>
				<label class="checkbox-inline"><input id="cs-draft" type="checkbox" checked> ${__("Include Draft")}</label></div>
			<div><button id="cs-refresh" class="btn btn-sm btn-primary">${__("Hitung Ulang")}</button></div>
		</div>
		<div id="cs-cards" class="row" style="margin-bottom:12px"></div>
		<div class="text-muted small" style="margin-bottom:8px">
			${__("Dihitung langsung dari Planting Record (Worker/Input/Equipment), Equipment Maintenance, Farm Expense, Harvest Record, dan Farm Sales Line.")}
		</div>
		<div id="cs-table" style="overflow-x:auto"></div>
	`);

	const esc = (v) =>
		frappe.utils.escape_html(v === undefined || v === null ? "" : String(v));
	const money = (v) => frappe.format(v || 0, { fieldtype: "Currency" });
	const num = (v, digits = 2) =>
		frappe.format(Number(v || 0), { fieldtype: "Float", precision: digits });

	function options(rows, labelFn) {
		return rows
			.map((row) => `<option value="${esc(row.name)}">${esc(labelFn(row))}</option>`)
			.join("");
	}

	function fill_select($el, rows, labelFn, keep) {
		const current = keep ? $el.val() : "";
		$el.html(
			`<option value="">${$el.data("placeholder") || __("Semua")}</option>` +
				options(rows, labelFn)
		);
		if (current && rows.some((row) => row.name === current)) $el.val(current);
	}

	function load_options() {
		Promise.all([
			frappe.db.get_list("Farm", {
				fields: ["name", "farm_name"],
				limit_page_length: 0,
				order_by: "farm_name asc",
			}),
			frappe.db.get_list("Farm Plot", {
				fields: ["name", "plot_name", "farm"],
				limit_page_length: 0,
				order_by: "plot_name asc",
			}),
			frappe.db.get_list("Planting Record", {
				fields: ["name", "judul", "farm", "farm_plot", "season"],
				limit_page_length: 0,
				order_by: "planting_date desc",
			}),
			frappe.db.get_list("Crop Season", {
				fields: ["name", "season_name", "farm"],
				limit_page_length: 0,
				order_by: "start_date desc",
			}),
		]).then(([farms, plots, plantings, seasons]) => {
			state.farms = farms || [];
			state.plots = plots || [];
			state.plantings = plantings || [];
			state.seasons = seasons || [];
			refresh_cascade();
			load();
		});
	}

	function refresh_cascade() {
		const farm = $body.find("#cs-farm").val();
		const plot = $body.find("#cs-plot").val();
		const plots = state.plots.filter((row) => !farm || row.farm === farm);
		fill_select($body.find("#cs-plot"), plots, (row) => row.plot_name || row.name, true);
		const selected_plot = $body.find("#cs-plot").val();
		const plantings = state.plantings.filter(
			(row) => (!farm || row.farm === farm) && (!selected_plot || row.farm_plot === selected_plot)
		);
		fill_select(
			$body.find("#cs-planting"),
			plantings,
			(row) => `${row.name}${row.judul ? " · " + row.judul : ""}`,
			true
		);
		const seasons = state.seasons.filter((row) => !farm || row.farm === farm);
		fill_select($body.find("#cs-season"), seasons, (row) => row.season_name || row.name, true);
	}

	function load() {
		frappe.call({
			method: "agriculture_management.cost_sheet.get_cost_sheet_data",
			args: {
				farm: $body.find("#cs-farm").val() || null,
				farm_plot: $body.find("#cs-plot").val() || null,
				planting_record: $body.find("#cs-planting").val() || null,
				season: $body.find("#cs-season").val() || null,
				include_draft: $body.find("#cs-draft").is(":checked") ? 1 : 0,
			},
			freeze: true,
			callback: (r) => render(r.message || { rows: [], totals: {} }),
		});
	}

	function render(data) {
		const totals = data.totals || {};
		const cards = [
			[__("Total Biaya"), money(totals.total_cost)],
			[__("Total Pendapatan"), money(totals.total_revenue)],
			[__("Gross Profit"), money(totals.gross_profit)],
			[__("Margin"), `${num(totals.profit_margin)} %`],
			[__("ROI"), `${num(totals.roi)} %`],
			[__("Biaya / Ha"), money(totals.cost_per_ha)],
			[__("Biaya / Kg"), money(totals.cost_per_kg)],
			[__("Total Hasil (Kg)"), num(totals.total_yield)],
			[__("Sisa Budget"), money(totals.budget_variance)],
		];
		$body.find("#cs-cards").html(
			cards
				.map(
					([label, value]) =>
						`<div class="col-sm-4 col-md-3" style="margin-bottom:8px"><div style="border:1px solid var(--border-color);border-radius:8px;padding:10px">
							<div class="text-muted small">${esc(label)}</div>
							<div style="font-size:18px;font-weight:700">${esc(value)}</div>
						</div></div>`
				)
				.join("")
		);

		const rows = data.rows || [];
		if (!rows.length) {
			$body.find("#cs-table").html(
				`<div class="text-muted">${__("Belum ada Planting Record sesuai filter.")}</div>`
			);
			return;
		}
		const columns = [
			[__("Season"), (r) => esc(r.season_name || r.season)],
			[__("Farm"), (r) => esc(r.farm_name || r.farm)],
			[__("Plot"), (r) => esc(r.plot_name || r.farm_plot)],
			[__("Planting"), (r) => `<a href="/app/planting-record/${encodeURIComponent(r.name)}">${esc(r.name)}</a>`],
			[__("Crop"), (r) => esc(r.crop_name || r.crop)],
			[__("Area (Ha)"), (r) => num(r.total_area)],
			[__("Labor"), (r) => money(r.labor_cost)],
			[__("Input"), (r) => money(r.input_cost)],
			[__("Equipment"), (r) => money(r.equipment_cost)],
			[__("Maintenance"), (r) => money(r.maintenance_cost)],
			[__("Overhead"), (r) => money(r.overhead_cost)],
			[__("Total Cost"), (r) => money(r.total_cost)],
			[__("Cost / Ha"), (r) => money(r.cost_per_ha)],
			[__("Yield (Kg)"), (r) => num(r.total_yield)],
			[__("Cost / Kg"), (r) => money(r.cost_per_kg)],
			[__("Revenue"), (r) => money(r.total_revenue)],
			[__("Gross Profit"), (r) => money(r.gross_profit)],
			[__("Margin %"), (r) => num(r.profit_margin)],
			[__("ROI %"), (r) => num(r.roi)],
			[__("Budget"), (r) => money(r.budget)],
			[__("Budget Var"), (r) => money(r.budget_variance)],
		];
		const html =
			`<table class="table table-bordered table-condensed" style="font-size:12px;white-space:nowrap">
				<thead><tr>${columns.map(([label]) => `<th>${esc(label)}</th>`).join("")}</tr></thead>
				<tbody>${rows
					.map(
						(row) =>
							`<tr>${columns.map(([, renderer]) => `<td>${renderer(row)}</td>`).join("")}</tr>`
					)
					.join("")}</tbody>
			</table>`;
		$body.find("#cs-table").html(html);
	}

	$body.find("#cs-farm").on("change", () => {
		$body.find("#cs-plot, #cs-planting, #cs-season").val("");
		refresh_cascade();
		load();
	});
	$body.find("#cs-plot").on("change", () => {
		$body.find("#cs-planting").val("");
		refresh_cascade();
		load();
	});
	$body.find("#cs-planting, #cs-season").on("change", load);
	$body.find("#cs-draft").on("change", load);
	$body.find("#cs-refresh").on("click", load);

	// Isi opsi farm dulu (select lain menyusul setelah data siap).
	frappe.db
		.get_list("Farm", {
			fields: ["name", "farm_name"],
			limit_page_length: 0,
			order_by: "farm_name asc",
		})
		.then((farms) => {
			state.farms = farms || [];
			$body
				.find("#cs-farm")
				.append(options(state.farms, (row) => row.farm_name || row.name));
		});

	load_options();
};