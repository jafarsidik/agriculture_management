// Copyright (c) 2026, Jafar Sidik and contributors
// Farm Cost Sheet Desk Page — tampilan laporan laba rugi untuk tim keuangan.

frappe.pages["agriculture-cost-sheet"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Farm Cost Sheet"),
		single_column: true,
	});

	const state = { farms: [], plots: [], plantings: [], seasons: [] };

	const $body = $(`<div style="padding:12px"></div>`).appendTo(page.body);
	$body.html(`
		<style>
			.cs-layout { display: flex; gap: 16px; align-items: flex-start; }
			.cs-side { width: 260px; flex: 0 0 260px; position: sticky; top: 8px; }
			.cs-main { flex: 1; min-width: 0; }
			.cs-context { border: 1px solid var(--border-color); border-radius: 8px; padding: 12px 14px; margin-bottom: 12px; background: var(--fg-color); }
			.cs-context-grid { display: flex; flex-wrap: wrap; gap: 6px 22px; font-size: 12px; }
			.cs-context-grid b { display: block; font-size: 11px; color: var(--text-muted); font-weight: 500; }
			.cs-card-group { margin-bottom: 14px; }
			.cs-card-group h5 { margin: 0 0 8px; font-size: 12px; letter-spacing: 0; text-transform: uppercase; }
			.cs-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
			.cs-card { border-radius: 8px; padding: 10px 12px; border: 1px solid transparent; }
			.cs-card .label { font-size: 11px; font-weight: 600; margin-bottom: 4px; }
			.cs-card .value { font-size: 17px; font-weight: 700; font-variant-numeric: tabular-nums; }
			.cs-card.revenue { background: #f0fdf4; border-color: #86efac; }
			.cs-card.revenue .label { color: #15803d; }
			.cs-card.revenue .value { color: #166534; }
			.cs-card.cost { background: #fef2f2; border-color: #fca5a5; }
			.cs-card.cost .label { color: #b91c1c; }
			.cs-card.cost .value { color: #991b1b; }
			.cs-card.production { background: #eff6ff; border-color: #93c5fd; }
			.cs-card.production .label { color: #1d4ed8; }
			.cs-card.production .value { color: #1e40af; }
			.cs-card.budget { background: #fffbeb; border-color: #fcd34d; }
			.cs-card.budget .label { color: #92400e; }
			.cs-card.budget .value { color: #78350f; }
			.cs-pl { max-width: 760px; }
			.cs-pl th { font-size: 12px; }
			.cs-pl td { font-size: 13px; font-variant-numeric: tabular-nums; }
			.cs-pl .group td { background: #f8fafc; font-weight: 700; font-size: 12px; text-transform: uppercase; letter-spacing: 0; }
			.cs-pl .total td { font-weight: 700; border-top: 2px solid var(--border-color); }
			.cs-pl .cost-row td:first-child { color: #991b1b; }
			.cs-pl .revenue-row td:first-child { color: #166534; }
			.cs-detail td, .cs-detail th { font-size: 12px; white-space: nowrap; }
			.cs-detail tbody tr { cursor: pointer; }
			.cs-detail tbody tr:hover { background: var(--highlight-color); }
			@media (max-width: 900px) {
				.cs-layout { flex-direction: column; }
				.cs-side { width: 100%; flex: 1 1 auto; position: static; }
			}
		</style>
		<div class="cs-layout">
			<div class="cs-side">
				<div style="border:1px solid var(--border-color);border-radius:8px;padding:12px;background:var(--fg-color)">
					<h5 style="margin:0 0 10px">${__("Filter")}</h5>
					<label class="small text-muted" for="cs-farm">${__("Farm")}</label>
					<select id="cs-farm" class="form-control input-sm" style="margin-bottom:8px"><option value="">${__("Semua Farm")}</option></select>
					<label class="small text-muted" for="cs-plot">${__("Farm Plot")}</label>
					<select id="cs-plot" class="form-control input-sm" style="margin-bottom:8px"><option value="">${__("Semua Plot")}</option></select>
					<label class="small text-muted" for="cs-planting">${__("Planting Record")}</label>
					<select id="cs-planting" class="form-control input-sm" style="margin-bottom:8px"><option value="">${__("Semua Planting")}</option></select>
					<label class="small text-muted" for="cs-season">${__("Season")}</label>
					<select id="cs-season" class="form-control input-sm" style="margin-bottom:8px"><option value="">${__("Semua Season")}</option></select>
					<label style="display:block;margin:8px 0"><input id="cs-draft" type="checkbox" checked> ${__("Include Draft")}</label>
					<button id="cs-refresh" class="btn btn-sm btn-primary btn-block">${__("Hitung Ulang")}</button>
				</div>
			</div>
			<div class="cs-main">
				<div id="cs-context" class="cs-context"></div>
				<div id="cs-revenue" class="cs-card-group"></div>
				<div id="cs-cost" class="cs-card-group"></div>
				<div id="cs-production" class="cs-card-group"></div>
				<div id="cs-pl-wrap"></div>
				<div id="cs-activity-wrap"></div>
				<div id="cs-detail-wrap"></div>
			</div>
		</div>
	`);

	const esc = (v) =>
		frappe.utils.escape_html(v === undefined || v === null ? "" : String(v));
	const money = (v) =>
		frappe.format(v || 0, { fieldtype: "Currency" }, { inline: 1 });
	const num = (v, digits = 2) =>
		frappe.format(Number(v || 0), { fieldtype: "Float", precision: digits }, { inline: 1 });
	const pct = (v) => `${num(v, 2)} %`;

	function options(rows, labelFn) {
		return rows
			.map((row) => `<option value="${esc(row.name)}">${esc(labelFn(row))}</option>`)
			.join("");
	}

	function fill_select($el, rows, labelFn, placeholder, keep) {
		const current = keep ? $el.val() : "";
		$el.html(`<option value="">${esc(placeholder)}</option>` + options(rows, labelFn));
		if (current && rows.some((row) => row.name === current)) $el.val(current);
	}

	function refresh_cascade() {
		const farm = $body.find("#cs-farm").val();
		const plots = state.plots.filter((row) => !farm || row.farm === farm);
		fill_select(
			$body.find("#cs-plot"),
			plots,
			(row) => row.plot_name || row.name,
			__("Semua Plot"),
			true
		);
		const selected_plot = $body.find("#cs-plot").val();
		const plantings = state.plantings.filter(
			(row) => (!farm || row.farm === farm) && (!selected_plot || row.farm_plot === selected_plot)
		);
		fill_select(
			$body.find("#cs-planting"),
			plantings,
			(row) => `${row.name}${row.judul ? " · " + row.judul : ""}`,
			__("Semua Planting"),
			true
		);
		const seasons = state.seasons.filter((row) => !farm || row.farm === farm);
		fill_select(
			$body.find("#cs-season"),
			seasons,
			(row) => row.season_name || row.name,
			__("Semua Season"),
			true
		);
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
			fill_select(
				$body.find("#cs-farm"),
				state.farms,
				(row) => row.farm_name || row.name,
				__("Semua Farm"),
				true
			);
			refresh_cascade();
			load();
		});
	}

	function load() {
		$body.find("#cs-pl-wrap").html(`<div class="text-muted">${__("Memuat laporan…")}</div>`);
		frappe.call({
			method: "agriculture_management.cost_sheet.get_cost_sheet_data",
			args: {
				farm: $body.find("#cs-farm").val() || null,
				farm_plot: $body.find("#cs-plot").val() || null,
				planting_record: $body.find("#cs-planting").val() || null,
				season: $body.find("#cs-season").val() || null,
				include_draft: $body.find("#cs-draft").is(":checked") ? 1 : 0,
			},
			callback: (r) => render(r.message || { rows: [], totals: {} }),
			error: () =>
				$body
					.find("#cs-pl-wrap")
					.html(`<div class="text-danger">${__("Gagal memuat data Cost Sheet.")}</div>`),
		});
	}

	function card_html(label, value, tone) {
		return `<div class="cs-card ${tone}"><div class="label">${esc(label)}</div><div class="value">${esc(value)}</div></div>`;
	}

	function render(data) {
		const rows = data.rows || [];
		const totals = data.totals || {};
		const focus = rows.length === 1 ? rows[0] : null;
		const use = focus || totals;

		render_context(focus, rows, totals);
		render_cards(use);
		render_pl(focus, rows, use);
		render_activity_costs(data.activity_costs || [], rows);
		render_detail(rows);
	}

	function render_context(focus, rows, totals) {
		if (!rows.length) {
			$body.find("#cs-context").html(
				`<div class="text-muted">${__("Tidak ada Planting Record untuk filter ini. Ubah filter atau tambah Planting Record.")}</div>`
			);
			return;
		}
		const items = focus
			? [
					[__("Season"), focus.season_name || focus.season],
					[__("Farm"), focus.farm_name || focus.farm],
					[__("Farm Plot"), focus.plot_name || focus.farm_plot],
					[__("Planting Record"), focus.name],
					[__("Crop"), focus.crop_name || focus.crop],
					[__("Luas (Ha)"), num(focus.total_area)],
					[__("Status"), focus.status],
				]
			: [
					[__("Cakupan"), __("Semua Planting sesuai filter")],
					[__("Jumlah Planting"), String(totals.count || rows.length)],
					[__("Total Luas (Ha)"), num(totals.total_area)],
				];
		$body.find("#cs-context").html(
			`<div style="font-weight:700;margin-bottom:8px">${__("Konteks Laporan")}</div>` +
				`<div class="cs-context-grid">${items
					.filter(([, value]) => value !== undefined && value !== null && value !== "")
					.map(([label, value]) => `<div><b>${esc(label)}</b>${esc(value)}</div>`)
					.join("")}</div>`
		);
	}

	function render_cards(use) {
		const revenueTone = (use.gross_profit || 0) < 0 ? "cost" : "revenue";
		$body.find("#cs-revenue").html(
			`<h5>${__("Pendapatan & Laba")}</h5><div class="cs-cards">` +
				card_html(__("Total Pendapatan"), money(use.total_revenue), "revenue") +
				card_html(__("Laba Kotor"), money(use.gross_profit), revenueTone) +
				card_html(__("Margin"), pct(use.profit_margin), revenueTone) +
				card_html(__("ROI"), pct(use.roi), revenueTone) +
				card_html(__("Pendapatan / Ha"), money(use.revenue_per_ha), "revenue") +
				`</div>`
		);
		$body.find("#cs-cost").html(
			`<h5>${__("Biaya")}</h5><div class="cs-cards">` +
				card_html(__("Total Biaya"), money(use.total_cost), "cost") +
				card_html(__("Tenaga Kerja"), money(use.labor_cost), "cost") +
				card_html(__("Input"), money(use.input_cost), "cost") +
				card_html(__("Alat"), money(use.equipment_cost), "cost") +
				card_html(__("Pemeliharaan"), money(use.maintenance_cost), "cost") +
				card_html(__("Overhead & Lainnya"), money(use.overhead_cost), "cost") +
				card_html(__("Biaya / Ha"), money(use.cost_per_ha), "cost") +
				card_html(__("Biaya / Kg"), money(use.cost_per_kg), "cost") +
				`</div>`
		);
		const budgetTone = (use.budget_variance || 0) < 0 ? "cost" : "budget";
		$body.find("#cs-production").html(
			`<h5>${__("Produksi & Budget")}</h5><div class="cs-cards">` +
				card_html(__("Total Hasil (Kg)"), num(use.total_yield), "production") +
				card_html(__("Hasil / Ha (Kg)"), num(use.yield_per_ha), "production") +
				card_html(__("Budget"), money(use.budget), "budget") +
				card_html(__("Sisa Budget"), money(use.budget_variance), budgetTone) +
				card_html(__("Budget Terpakai"), pct(use.budget_used_pct), "budget") +
				`</div>`
		);
	}

	function render_pl(focus, rows, use) {
		if (!rows.length) {
			$body.find("#cs-pl-wrap").html("");
			return;
		}
		const title = focus
			? `${__("Laporan Laba Rugi")}: ${focus.name}`
			: `${__("Laporan Laba Rugi")}: ${__("Total")} (${rows.length} ${__("Planting")})`;
		const row = (label, value, cls = "") =>
			`<tr class="${cls}"><td>${esc(label)}</td><td class="text-right">${esc(value)}</td></tr>`;
		const group = (label) => `<tr class="group"><td colspan="2">${esc(label)}</td></tr>`;
		const profitClass = (use.gross_profit || 0) < 0 ? "cost-row" : "revenue-row";
		$body.find("#cs-pl-wrap").html(
			`<h5 style="margin:4px 0 8px">${esc(title)}</h5>` +
				`<table class="table table-bordered table-condensed cs-pl">
					<thead><tr><th>${__("Keterangan")}</th><th class="text-right">${__("Nilai")}</th></tr></thead>
					<tbody>
						${group(__("Pendapatan"))}
						${row(__("Total Pendapatan"), money(use.total_revenue), "revenue-row")}
						${group(__("Biaya"))}
						${row(__("Biaya Tenaga Kerja"), money(use.labor_cost), "cost-row")}
						${row(__("Biaya Input"), money(use.input_cost), "cost-row")}
						${row(__("Biaya Alat"), money(use.equipment_cost), "cost-row")}
						${row(__("Biaya Pemeliharaan"), money(use.maintenance_cost), "cost-row")}
						${row(__("Overhead & Biaya Lainnya"), money(use.overhead_cost), "cost-row")}
						${row(__("Total Biaya"), money(use.total_cost), "total cost-row")}
						${group(__("Laba & Efisiensi"))}
						${row(__("Laba Kotor"), money(use.gross_profit), `total ${profitClass}`)}
						${row(__("Margin"), pct(use.profit_margin))}
						${row(__("ROI"), pct(use.roi))}
						${row(__("Biaya per Ha"), money(use.cost_per_ha))}
						${row(__("Biaya per Kg"), money(use.cost_per_kg))}
						${row(__("Pendapatan per Ha"), money(use.revenue_per_ha))}
						${group(__("Produksi & Budget"))}
						${row(__("Total Hasil (Kg)"), num(use.total_yield))}
						${row(__("Hasil per Ha (Kg)"), num(use.yield_per_ha))}
						${row(__("Budget"), money(use.budget))}
						${row(__("Sisa Budget"), money(use.budget_variance))}
						${row(__("Budget Terpakai"), pct(use.budget_used_pct))}
					</tbody>
				</table>`
		);
	}

	function render_activity_costs(activityCosts, rows) {
		if (!rows.length || !activityCosts.length) {
			$body.find("#cs-activity-wrap").html("");
			return;
		}
		const body = activityCosts
			.map((r) => {
				const variance = r.variance || 0;
				const varianceClass =
					variance > 0 ? "text-danger" : variance < 0 ? "text-success" : "";
				return (
					`<tr><td>${esc(r.activity_name)}</td>` +
					`<td class="text-right">${esc(money(r.planned_cost))}</td>` +
					`<td class="text-right">${esc(money(r.actual_cost))}</td>` +
					`<td class="text-right ${varianceClass}">${esc(money(r.variance))}</td></tr>`
				);
			})
			.join("");
		const title =
			rows.length > 1
				? __("Biaya per Aktivitas (Total sesuai filter)")
				: __("Biaya per Aktivitas");
		$body.find("#cs-activity-wrap").html(
			`<h5 style="margin:16px 0 8px">${esc(title)}</h5>` +
				`<div style="overflow-x:auto"><table class="table table-bordered table-condensed cs-detail">
					<thead><tr>
						<th>${esc(__("Aktivitas"))}</th>
						<th class="text-right">${esc(__("Rencana"))}</th>
						<th class="text-right">${esc(__("Aktual"))}</th>
						<th class="text-right">${esc(__("Selisih"))}</th>
					</tr></thead>
					<tbody>${body}</tbody>
				</table></div>`
		);
	}

	function render_detail(rows) {
		if (rows.length <= 1) {
			$body.find("#cs-detail-wrap").html("");
			return;
		}
		const cols = [
			[__("Planting"), (r) => `<a href="#" data-pick="${esc(r.name)}">${esc(r.name)}</a>`],
			[__("Season"), (r) => esc(r.season_name || r.season)],
			[__("Farm / Plot"), (r) => esc(`${r.farm_name || r.farm} / ${r.plot_name || r.farm_plot}`)],
			[__("Pendapatan"), (r) => money(r.total_revenue)],
			[__("Biaya"), (r) => money(r.total_cost)],
			[__("Laba Kotor"), (r) => money(r.gross_profit)],
			[__("Margin"), (r) => pct(r.profit_margin)],
			[__("ROI"), (r) => pct(r.roi)],
		];
		$body.find("#cs-detail-wrap").html(
			`<h5 style="margin:16px 0 8px">${__("Rincian per Planting")}</h5>` +
				`<div style="overflow-x:auto"><table class="table table-bordered table-condensed cs-detail">
					<thead><tr>${cols.map(([label]) => `<th>${esc(label)}</th>`).join("")}</tr></thead>
					<tbody>${rows
						.map(
							(r) =>
								`<tr>${cols.map(([, renderer]) => `<td>${renderer(r)}</td>`).join("")}</tr>`
						)
						.join("")}</tbody>
				</table></div>`
		);
		$body.find("[data-pick]").on("click", function (e) {
			e.preventDefault();
			$body.find("#cs-planting").val($(this).data("pick"));
			load();
		});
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

	load_options();
};