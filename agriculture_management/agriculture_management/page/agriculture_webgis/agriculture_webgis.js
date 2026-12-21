// Copyright (c) 2026, Jafar Sidik and contributors
// WebGIS Desk Page — Leaflet, tanpa build frontend terpisah.

frappe.pages["agriculture-webgis"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("WebGIS"),
		single_column: true,
	});

	const API = "agriculture_management.field_api.api.gis.";
	const LAYERS = [
		{ id: "farm", label: "Farm", color: "#0f766e", kind: "polygon", default: true },
		{ id: "farm_plot", label: "Farm Plot", color: "#15803d", kind: "polygon", default: true },
		{ id: "plant_geotag", label: "Plant Geotag", color: "#2563eb", kind: "point", default: true },
		{ id: "harvest_record", label: "Panen", color: "#d97706", kind: "point" },
		{ id: "irrigation_log", label: "Irigasi", color: "#0284c7", kind: "point" },
		{ id: "farm_expense", label: "Biaya", color: "#dc2626", kind: "point" },
		{ id: "crop_observation", label: "Observasi", color: "#7c3aed", kind: "point" },
		{ id: "soil_test", label: "Uji Tanah", color: "#a16207", kind: "point" },
		{ id: "plant_health", label: "Kesehatan Tanaman", color: "#be123c", kind: "point" },
	];
	const state = {
		map: null,
		groups: {},
		loaded: {},
		selected: null,
		choropleth: "none",
		metrics: {},
		live: false,
		devices: false,
		measureGroup: null,
		liveGroup: null,
		deviceGroup: null,
		liveTimer: null,
		drawMode: null,
		boundaryTarget: null,
	};

	const $body = $(
		`<div style="display:flex;height:calc(100vh - 150px);min-height:600px;border-top:1px solid var(--border-color)"></div>`
	).appendTo(page.body);
	const $side = $(
		`<div style="width:300px;flex:0 0 300px;overflow:auto;padding:12px;border-right:1px solid var(--border-color);background:var(--fg-color)"></div>`
	).appendTo($body);
	const $mapWrap = $(
		`<div style="flex:1;min-width:0;position:relative"></div>`
	).appendTo($body);
	const $map = $(`<div id="agri-webgis-map" style="position:absolute;inset:0"></div>`).appendTo(
		$mapWrap
	);
	const $detail = $(
		`<div style="width:320px;flex:0 0 320px;overflow:auto;padding:12px;border-left:1px solid var(--border-color);background:var(--fg-color)"></div>`
	).appendTo($body);

	const esc = (value) =>
		frappe.utils.escape_html(value === undefined || value === null ? "" : String(value));
	const canReview = () =>
		(frappe.boot.user.roles || []).some((r) =>
			["Administrator", "System Manager", "AG Manager"].includes(r)
		);

	$side.html(`
		<div class="agri-section" style="margin-bottom:14px">
			<h5 style="margin-bottom:8px">${__("Layer")}</h5>
			${LAYERS.map(
				(layer) =>
					`<label style="display:block;margin:3px 0"><input type="checkbox" data-layer="${layer.id}" ${
						layer.default ? "checked" : ""
					}> ${esc(layer.label)}</label>`
			).join("")}
		</div>
		<div class="agri-section" style="margin-bottom:14px">
			<h5 style="margin-bottom:8px">${__("Filter")}</h5>
			<label style="display:block;font-size:11px">${__("Farm")}</label>
			<select id="agri-farm" class="form-control input-xs" style="margin-bottom:6px"><option value="">${__("Semua Farm")}</option></select>
			<label style="display:block;font-size:11px">${__("Crop")}</label>
			<select id="agri-crop" class="form-control input-xs" style="margin-bottom:6px"><option value="">${__("Semua Crop")}</option></select>
			<label style="display:block;font-size:11px">${__("Kondisi Tanaman")}</label>
			<select id="agri-kondisi" class="form-control input-xs" style="margin-bottom:6px">
				<option value="">${__("Semua kondisi")}</option>
				<option>Baik</option><option>Tumbuh</option><option>Sedang</option><option>Mati</option>
			</select>
			<label style="display:block;font-size:11px">${__("Validasi")}</label>
			<select id="agri-validasi" class="form-control input-xs" style="margin-bottom:8px">
				<option value="">${__("Semua validasi")}</option>
				<option>Perlu Review</option><option>Disetujui</option><option>Ditolak</option>
			</select>
			<button id="agri-apply" class="btn btn-xs btn-primary">${__("Terapkan")}</button>
			<button id="agri-reset" class="btn btn-xs btn-default">${__("Reset")}</button>
		</div>
		<div class="agri-section" style="margin-bottom:14px">
			<h5 style="margin-bottom:8px">${__("Peta")}</h5>
			<label style="display:block;font-size:11px">${__("Choropleth plot")}</label>
			<select id="agri-choropleth" class="form-control input-xs" style="margin-bottom:6px">
				<option value="none">${__("Tanpa choropleth")}</option>
				<option value="yield">${__("Hasil panen (kg)")}</option>
				<option value="cost">${__("Biaya per ha")}</option>
				<option value="progress">${__("Progres tanaman (%)")}</option>
			</select>
			<label style="display:block;margin:3px 0"><input id="agri-live" type="checkbox"> ${__("Posisi AG Field Officer")}</label>
			<label style="display:block;margin:3px 0"><input id="agri-devices" type="checkbox"> ${__("Posisi Device")}</label>
			<button id="agri-distance" class="btn btn-xs btn-default">${__("Ukur Jarak")}</button>
			<button id="agri-area" class="btn btn-xs btn-default">${__("Ukur Luas")}</button>
			<button id="agri-clear-measure" class="btn btn-xs btn-default">${__("Hapus Ukuran")}</button>
		</div>
		<div class="agri-section" style="margin-bottom:14px">
			<h5 style="margin-bottom:8px">${__("Batas & Export")}</h5>
			<button id="agri-edit-boundary" class="btn btn-xs btn-default" disabled>${__("Gambar Ulang Batas")}</button>
			<button id="agri-export-geojson" class="btn btn-xs btn-default">${__("Export GeoJSON")}</button>
			<button id="agri-export-csv" class="btn btn-xs btn-default">${__("Export CSV")}</button>
		</div>
		<div id="agri-status" class="text-muted small"></div>
	`);

	$detail.html(`<div class="text-muted small">${__("Klik fitur di peta untuk melihat detail.")}</div>`);

	frappe.require(["leaflet.bundle.js", "leaflet.bundle.css"], () => {
		const defaults = frappe.utils.map_defaults || {};
		if (window.L && defaults.image_path) L.Icon.Default.imagePath = defaults.image_path;
		// Selalu mulai di Indonesia; pengguna bisa zoom/geser sendiri.
		const map = L.map("agri-webgis-map", { zoomControl: true }).setView([-2.5, 118], 5);
		state.map = map;
		wrapper._agri_webgis_map = map;

		const osm = L.tileLayer(
			(defaults.tiles && defaults.tiles.default_tile && defaults.tiles.default_tile.url) ||
				"https://tile.openstreetmap.org/{z}/{x}/{y}.png",
			{
				attribution: "© OpenStreetMap",
				maxZoom: 19,
			}
		).addTo(map);
		const sat = L.tileLayer(
			"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
			{ attribution: "© Esri", maxZoom: 19 }
		);
		L.control.layers({ OSM: osm, Satelit: sat }).addTo(map);
		L.control.scale({ imperial: false }).addTo(map);

		LAYERS.forEach((layer) => {
			state.groups[layer.id] = L.featureGroup().addTo(map);
		});
		state.measureGroup = L.featureGroup().addTo(map);
		state.liveGroup = L.featureGroup().addTo(map);
		state.deviceGroup = L.featureGroup().addTo(map);

		map.on("moveend", debounce(load_features, 400));
		bind_controls();
		load_selects();
		load_features();
	});

	function set_status(text) {
		$side.find("#agri-status").text(text || "");
	}

	function debounce(fn, wait) {
		let timer = null;
		return function (...args) {
			clearTimeout(timer);
			timer = setTimeout(() => fn.apply(this, args), wait);
		};
	}

	function visible_layers() {
		return LAYERS.filter((layer) => $side.find(`input[data-layer="${layer.id}"]`).is(":checked"));
	}

	function filter_value(id) {
		return String($side.find(id).val() || "");
	}

	function filters_for(layer_id) {
		const filters = [];
		const farm = filter_value("#agri-farm");
		const crop = filter_value("#agri-crop");
		const kondisi = filter_value("#agri-kondisi");
		const validasi = filter_value("#agri-validasi");

		if (farm) {
			if (layer_id === "farm") filters.push(["name", "=", farm]);
			else filters.push(["farm", "=", farm]);
		}
		if (crop && (layer_id === "plant_geotag" || layer_id === "harvest_record")) {
			filters.push(["crop", "=", crop]);
		}
		if (kondisi && layer_id === "plant_geotag") filters.push(["kondisi", "=", kondisi]);
		if (validasi && layer_id === "plant_geotag") {
			filters.push(["status_validasi", "=", validasi]);
		}
		return filters;
	}

	function load_features() {
		const map = state.map;
		if (!map) return;
		const b = map.getBounds();
		const bbox = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()];
		const zoom = map.getZoom();
		const layers = visible_layers();

		LAYERS.forEach((layer) => {
			if (!layers.includes(layer)) {
				state.groups[layer.id].clearLayers();
				state.loaded[layer.id] = [];
			}
		});

		if (!layers.length) {
			set_status(__("Pilih minimal satu layer."));
			return;
		}
		set_status(__("Memuat fitur…"));

		let pending = layers.length;
		layers.forEach((layer) => {
			frappe.call({
				method: API + "get_features",
				args: {
					layer: layer.id,
					bbox: bbox,
					zoom: zoom,
					filters: filters_for(layer.id),
				},
				callback: (r) => {
					render_layer(layer, r.message || { features: [] });
					pending -= 1;
					if (pending <= 0) set_status(__("Selesai."));
				},
				error: () => {
					pending -= 1;
					if (pending <= 0) set_status(__("Sebagian layer gagal dimuat."));
				},
			});
		});
	}

	function render_layer(layer, collection) {
		const group = state.groups[layer.id];
		group.clearLayers();
		state.loaded[layer.id] = collection.features || [];

		(collection.features || []).forEach((feature) => {
			const props = feature.properties || {};
			const geometry = feature.geometry || {};
			if (props.cluster) {
				const [lng, lat] = geometry.coordinates || [];
				const marker = L.circleMarker([lat, lng], {
					radius: 12,
					color: "#334155",
					fillColor: layer.color,
					fillOpacity: 0.8,
					weight: 2,
				});
				marker.bindTooltip(`${esc(props.point_count)} ${__("fitur")}`, { permanent: false });
				marker.on("click", () => state.map.setView([lat, lng], Math.min(state.map.getZoom() + 2, 18)));
				group.addLayer(marker);
				return;
			}

			if (geometry.type === "Polygon" || geometry.type === "MultiPolygon") {
				const style = feature_style(layer, feature);
				const geo = L.geoJSON(feature, { style });
				geo.eachLayer((child) => {
					child.bindTooltip(esc(props.label || props.name || ""));
					child.on("click", () => select_feature(layer, props));
				});
				group.addLayer(geo);
				return;
			}

			const [lng, lat] = geometry.coordinates || [];
			if (!Number.isFinite(Number(lat)) || !Number.isFinite(Number(lng))) return;
			const marker = L.circleMarker([lat, lng], {
				radius: 6,
				color: "#ffffff",
				weight: 1,
				fillColor: layer.color,
				fillOpacity: 0.9,
			});
			marker.bindTooltip(esc(props.label || props.name || ""));
			marker.on("click", () => select_feature(layer, props));
			group.addLayer(marker);
		});
	}

	function feature_style(layer, feature) {
		let color = layer.color;
		if (layer.id === "farm_plot" && state.choropleth !== "none") {
			const metric = state.metrics[feature.properties && feature.properties.name];
			if (metric) color = choropleth_color(metric);
		}
		return { color, weight: 2, fillColor: color, fillOpacity: 0.18 };
	}

	function choropleth_color(metric) {
		const value =
			state.choropleth === "yield"
				? metric.yield_kg
				: state.choropleth === "cost"
				? metric.cost_per_ha
				: metric.progress_pct;
		const values = Object.values(state.metrics).map((m) =>
			state.choropleth === "yield"
				? m.yield_kg
				: state.choropleth === "cost"
				? m.cost_per_ha
				: m.progress_pct
		);
		const max = Math.max(1, ...values.map((v) => Number(v) || 0));
		if (state.choropleth === "progress") {
			if (value >= 75) return "#dc2626";
			if (value >= 50) return "#f97316";
			if (value >= 25) return "#fbbf24";
			return "#fde68a";
		}
		const ratio = (Number(value) || 0) / max;
		if (ratio >= 0.8) return "#dc2626";
		if (ratio >= 0.6) return "#f97316";
		if (ratio >= 0.4) return "#fbbf24";
		return "#fde68a";
	}

	function select_feature(layer, props) {
		state.selected = { layer, props };
		$side.find("#agri-edit-boundary").prop(
			"disabled",
			!["farm", "farm_plot"].includes(layer.id)
		);
		$detail.html(`<div class="text-muted small">${__("Memuat detail…")}</div>`);
		frappe.call({
			method: API + "get_feature_detail",
			args: { doctype: props.doctype || layer.id, name: props.name },
			callback: (r) => render_detail(r.message || {}, layer),
			error: () => $detail.html(`<div class="text-danger small">${__("Gagal memuat detail.")}</div>`),
		});
	}

	function render_detail(data, layer) {
		const doctype = data.doctype || (layer && layer.id) || "";
		const rows = detail_rows(data);
		const photos = (data.foto || [])
			.filter((photo) => photo && photo.url)
			.map(
				(photo) =>
					`<a href="${esc(photo.url)}" target="_blank"><img src="${esc(photo.url)}" style="width:72px;height:72px;object-fit:cover;border-radius:4px;margin:2px"></a>`
			)
			.join("");
		let actions = `<button class="btn btn-xs btn-default" data-open>${__("Buka Dokumen")}</button>`;
		if (["Farm", "Farm Plot"].includes(doctype)) {
			actions += ` <button class="btn btn-xs btn-default" data-boundary>${__("Gambar Ulang Batas")}</button>`;
		}
		if (doctype === "Plant Geotag" && canReview()) {
			actions += ` <button class="btn btn-xs btn-success" data-review="setujui">${__("Setujui")}</button>`;
			actions += ` <button class="btn btn-xs btn-danger" data-review="tolak">${__("Tolak")}</button>`;
		}
		$detail.html(
			`<h5 style="margin-bottom:8px">${esc(data.label || data.name || "")}</h5>` +
				`<div class="text-muted small" style="margin-bottom:8px">${esc(doctype)} · ${esc(data.name)}</div>` +
				`<table class="table table-condensed" style="font-size:12px"><tbody>${rows
					.map((row) => `<tr><td class="text-muted">${esc(row[0])}</td><td>${esc(row[1])}</td></tr>`)
					.join("")}</tbody></table>` +
				(photos ? `<div>${photos}</div>` : "") +
				`<div style="margin-top:8px">${actions}</div>`
		);
		$detail.find("[data-open]").on("click", () => frappe.set_route("Form", doctype, data.name));
		$detail.find("[data-boundary]").on("click", () => start_boundary(doctype, data.name));
		$detail.find("[data-review]").on("click", function () {
			const keputusan = $(this).data("review");
			frappe.call({
				method: API + "review_validation",
				args: { doctype, name: data.name, keputusan },
				callback: () => {
					frappe.show_alert({ message: __("Status validasi diperbarui"), indicator: "green" });
					load_features();
					select_feature(state.selected.layer, state.selected.props);
				},
			});
		});
	}

	function detail_rows(data) {
		const keys = [
			["farm_label", __("Farm")],
			["farm_plot_label", __("Farm Plot")],
			["crop_label", __("Crop")],
			["area", __("Area (Ha)")],
			["total_area", __("Total Area (Ha)")],
			["plant_count", __("Jumlah Tanaman")],
			["jumlah_plot", __("Jumlah Plot")],
			["jumlah_tanaman", __("Jumlah Tanaman")],
			["status_validasi", __("Validasi")],
			["status", __("Status")],
			["tanggal", __("Tanggal")],
			["harvest_date", __("Tanggal Panen")],
			["activity_date", __("Tanggal Aktivitas")],
			["total_net_weight", __("Berat (Kg)")],
			["total_value", __("Nilai")],
			["amount", __("Jumlah")],
			["expense_category", __("Kategori")],
		];
		const rows = [];
		keys.forEach(([key, label]) => {
			if (data[key] === undefined || data[key] === null || data[key] === "") return;
			rows.push([label, data[key]]);
		});
		return rows.length ? rows : [[__("Nama"), data.label || data.name]];
	}

	function start_boundary(doctype, name) {
		if (!["Farm", "Farm Plot"].includes(doctype)) return;
		state.drawMode = "boundary";
		state.boundaryTarget = { doctype, name };
		set_status(__("Gambar polygon batas baru di peta."));
		new L.Draw.Polygon(state.map, { allowIntersection: false, showArea: true }).enable();
	}

	function start_measure(kind) {
		state.drawMode = "measure";
		state.boundaryTarget = null;
		set_status(kind === "polyline" ? __("Klik titik untuk mengukur jarak.") : __("Klik titik untuk mengukur luas."));
		if (kind === "polyline") new L.Draw.Polyline(state.map, { metric: true }).enable();
		else new L.Draw.Polygon(state.map, { allowIntersection: false, showArea: true }).enable();
	}

	function bind_controls() {
		const map = state.map;
		map.on(L.Draw.Event.CREATED, (event) => {
			if (state.drawMode === "boundary" && state.boundaryTarget) {
				const target = state.boundaryTarget;
				state.drawMode = null;
				state.boundaryTarget = null;
				const geojson = event.layer.toGeoJSON();
				const geometry = geojson.geometry || geojson;
				frappe.call({
					method: API + "save_boundary",
					args: { doctype: target.doctype, name: target.name, boundary: geometry },
					callback: (r) => {
						const result = r.message || {};
						frappe.show_alert({
							message: result.warnings && result.warnings.length
								? __("Batas tersimpan. {0}", [result.warnings.join(" ")])
								: __("Batas tersimpan."),
							indicator: "green",
						});
						load_features();
					},
					error: () => set_status(__("Gagal menyimpan batas.")),
				});
				return;
			}
			if (state.drawMode === "measure") {
				state.drawMode = null;
				const layer = event.layer;
				state.measureGroup.addLayer(layer);
				if (layer.getLatLngs) {
					const latlngs = layer.getLatLngs();
					const flat = Array.isArray(latlngs[0]) ? latlngs[0] : latlngs;
					let meters = 0;
					for (let i = 1; i < flat.length; i++) {
						meters += map.distance(flat[i - 1], flat[i]);
					}
					let label = `${(meters / 1000).toFixed(2)} km`;
					if (layer instanceof L.Polygon && L.GeometryUtil && L.GeometryUtil.geodesicArea) {
						const area = L.GeometryUtil.geodesicArea(flat);
						label = `${(area / 10000).toFixed(2)} ha`;
					}
					layer.bindTooltip(label, { permanent: true }).openTooltip();
				}
			}
		});

		$side.find("input[data-layer]").on("change", load_features);
		$side.find("#agri-apply").on("click", load_features);
		$side.find("#agri-reset").on("click", () => {
			$side.find("#agri-farm, #agri-crop, #agri-kondisi, #agri-validasi").val("");
			load_features();
		});
		$side.find("#agri-choropleth").on("change", function () {
			state.choropleth = $(this).val();
			state.metrics = {};
			const farm = filter_value("#agri-farm");
			if (state.choropleth !== "none") {
				if (!farm) {
					frappe.msgprint(__("Pilih Farm dulu untuk choropleth."));
					$(this).val("none");
					state.choropleth = "none";
				} else {
					frappe.call({
						method: API + "get_plot_metrics",
						args: { farm },
						callback: (r) => {
							state.metrics = {};
							((r.message || {}).plots || []).forEach((plot) => {
								state.metrics[plot.id] = plot;
							});
							load_features();
						},
					});
					return;
				}
			}
			load_features();
		});
		$side.find("#agri-live").on("change", function () {
			state.live = $(this).is(":checked");
			load_live();
		});
		$side.find("#agri-devices").on("change", function () {
			state.devices = $(this).is(":checked");
			load_live();
		});
		$side.find("#agri-distance").on("click", () => start_measure("polyline"));
		$side.find("#agri-area").on("click", () => start_measure("polygon"));
		$side.find("#agri-clear-measure").on("click", () => state.measureGroup.clearLayers());
		$side.find("#agri-edit-boundary").on("click", () => {
			if (!state.selected || !["farm", "farm_plot"].includes(state.selected.layer.id)) {
				frappe.msgprint(__("Pilih Farm atau Farm Plot dulu."));
				return;
			}
			start_boundary(state.selected.layer.id === "farm" ? "Farm" : "Farm Plot", state.selected.props.name);
		});
		$side.find("#agri-export-geojson").on("click", export_geojson);
		$side.find("#agri-export-csv").on("click", export_csv);
	}

	function load_selects() {
		frappe.db
			.get_list("Farm", { fields: ["name", "farm_name"], limit_page_length: 0 })
			.then((rows) => {
				rows.forEach((row) =>
					$side
						.find("#agri-farm")
						.append(`<option value="${esc(row.name)}">${esc(row.farm_name || row.name)}</option>`)
				);
			});
		frappe.db
			.get_list("Crop", { fields: ["name", "crop_name"], limit_page_length: 0 })
			.then((rows) => {
				rows.forEach((row) =>
					$side
						.find("#agri-crop")
						.append(`<option value="${esc(row.name)}">${esc(row.crop_name || row.name)}</option>`)
				);
			});
	}

	function load_live() {
		if (state.liveTimer) {
			clearInterval(state.liveTimer);
			state.liveTimer = null;
		}
		state.liveGroup.clearLayers();
		state.deviceGroup.clearLayers();
		if (!state.live && !state.devices) return;

		if (state.live) {
			frappe.call({
				method: API + "get_field_officer_live",
				callback: (r) => {
					(r.message || []).forEach((row) => {
						if (!row.posisi) return;
						const marker = L.circleMarker([row.posisi[1], row.posisi[0]], {
							radius: 8,
							color: "#ffffff",
							weight: 2,
							fillColor: row.status_online ? "#16a34a" : "#64748b",
							fillOpacity: 1,
						});
						marker.bindTooltip(esc(row.nama || row.field_officer));
						state.liveGroup.addLayer(marker);
					});
				},
			});
		}
		if (state.devices) {
			frappe.call({
				method: API + "get_devices",
				callback: (r) => {
					(r.message || []).forEach((row) => {
						if (row.latitude === null || row.longitude === null) return;
						const marker = L.circleMarker([row.latitude, row.longitude], {
							radius: 5,
							color: "#ffffff",
							weight: 1,
							fillColor: "#7c3aed",
							fillOpacity: 1,
						});
						marker.bindTooltip(esc(row.device_id));
						state.deviceGroup.addLayer(marker);
					});
				},
			});
		}
		state.liveTimer = setInterval(load_live, 30000);
	}

	function current_features() {
		return Object.values(state.loaded).flat();
	}

	function download(filename, content, mime) {
		const blob = new Blob([content], { type: mime });
		const url = URL.createObjectURL(blob);
		const link = document.createElement("a");
		link.href = url;
		link.download = filename;
		document.body.appendChild(link);
		link.click();
		link.remove();
		URL.revokeObjectURL(url);
	}

	function export_geojson() {
		const features = current_features();
		download(
			`webgis-${frappe.datetime.now_datetime().replace(/[: ]/g, "-")}.geojson`,
			JSON.stringify({ type: "FeatureCollection", features }, null, 2),
			"application/geo+json"
		);
	}

	function export_csv() {
		const features = current_features();
		const rows = features.map((f) => f.properties || {});
		const keys = [...new Set(rows.flatMap((row) => Object.keys(row)))];
		const escape_csv = (value) => `"${String(value === undefined || value === null ? "" : value).replace(/"/g, '""')}"`;
		const csv = [keys.map(escape_csv).join(",")]
			.concat(rows.map((row) => keys.map((key) => escape_csv(row[key])).join(",")))
			.join("\n");
		download(
			`webgis-${frappe.datetime.now_datetime().replace(/[: ]/g, "-")}.csv`,
			csv,
			"text/csv"
		);
	}
};

frappe.pages["agriculture-webgis"].on_page_show = function (wrapper) {
	if (wrapper._agri_webgis_map) {
		setTimeout(() => wrapper._agri_webgis_map.invalidateSize(), 150);
	}
};