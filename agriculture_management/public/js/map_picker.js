// Copyright (c) 2026, Jafar Sidik and contributors
// Map picker untuk form Farm / Farm Plot.
// Klik peta = set latitude/longitude. Gambar polygon = set boundary + bbox.

frappe.provide("frappe.agriculture");

frappe.agriculture.render_map_picker = function (frm, opts) {
	opts = Object.assign(
		{
			map_field: "map_picker_html",
			lat_field: "latitude",
			lon_field: "longitude",
			boundary_field: "boundary",
			bbox_field: "bbox",
			farm_field: null,
			height: 420,
		},
		opts || {}
	);

	const field = frm.fields_dict[opts.map_field];
	if (!field || !field.$wrapper) return;

	const map_id = `agri-map-${frappe.dom.get_unique_id()}`;
	field.$wrapper.html(
		`<div class="agri-map-wrap" style="border:1px solid var(--border-color);border-radius:8px;overflow:hidden">
			<div id="${map_id}" style="height:${opts.height}px;z-index:1"></div>
			<div class="text-muted small" style="padding:6px 8px;background:var(--control-bg)">
				Klik peta untuk menaruh titik lokasi. Gunakan ikon <b>polygon</b> di kanan atas untuk menggambar batas,
				lalu <b>Save</b> untuk menyimpan perubahan.
			</div>
		</div>`
	);

	frappe.require(["leaflet.bundle.js", "leaflet.bundle.css"], () => {
		const el = document.getElementById(map_id);
		if (!el) return;

		const defaults = frappe.utils.map_defaults || {};
		if (window.L && defaults.image_path) {
			L.Icon.Default.imagePath = defaults.image_path;
		}

		let center = defaults.center || [-2.5, 118];
		let zoom = defaults.zoom || 5;
		const lat = _agri_to_num(frm.doc[opts.lat_field]);
		const lon = _agri_to_num(frm.doc[opts.lon_field]);
		if (lat && lon) {
			center = [lat, lon];
			zoom = 15;
		}

		const map = L.map(el, { scrollWheelZoom: true }).setView(center, zoom);
		const tile =
			(defaults.tiles && defaults.tiles.default_tile) ||
			{
				url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
				options: { attribution: "© OpenStreetMap" },
			};
		L.tileLayer(tile.url, tile.options || {}).addTo(map);
		L.control.scale({ imperial: false }).addTo(map);

		const drawn = new L.FeatureGroup().addTo(map);
		let marker = null;
		let drawing = false;

		const set_marker = (latlng) => {
			if (marker) {
				marker.setLatLng(latlng);
			} else {
				marker = L.marker(latlng, { draggable: true }).addTo(map);
				marker.on("dragend", () => {
					const p = marker.getLatLng();
					frm.set_value(opts.lat_field, p.lat);
					frm.set_value(opts.lon_field, p.lng);
				});
			}
			frm.set_value(opts.lat_field, latlng.lat);
			frm.set_value(opts.lon_field, latlng.lng);
		};

		if (lat && lon) {
			set_marker(L.latLng(lat, lon));
		}

		const boundary = _agri_parse_json(frm.doc[opts.boundary_field]);
		if (boundary) {
			try {
				const layer = L.geoJSON(boundary, {
					style: { color: "#0f766e", weight: 2, fillOpacity: 0.12 },
				});
				layer.addTo(drawn);
				map.fitBounds(layer.getBounds(), { padding: [20, 20] });
			} catch (e) {
				// boundary lama tidak valid; biarkan user menggambar ulang
			}
		}

		// Referensi batas Farm untuk Farm Plot.
		if (opts.farm_field && frm.doc[opts.farm_field]) {
			frappe.db.get_value(
				"Farm",
				frm.doc[opts.farm_field],
				["boundary", "latitude", "longitude"],
				(r) => {
					if (!r) return;
					const farm_boundary = _agri_parse_json(r.boundary);
					if (farm_boundary) {
						try {
							const ref = L.geoJSON(farm_boundary, {
								style: {
									color: "#64748b",
									weight: 2,
									dashArray: "6 6",
									fill: false,
								},
								interactive: false,
							}).addTo(map);
							if (!boundary && !(lat && lon)) {
								map.fitBounds(ref.getBounds(), { padding: [20, 20] });
							}
						} catch (e) {
							// abaikan boundary farm yang tidak valid
						}
					} else if (!boundary && !(lat && lon) && r.latitude && r.longitude) {
						map.setView([_agri_to_num(r.latitude), _agri_to_num(r.longitude)], 14);
					}
				}
			);
		}

		map.on("click", (e) => {
			if (drawing) return;
			set_marker(e.latlng);
		});

		const draw_control = new L.Control.Draw({
			draw: {
				polygon: { allowIntersection: false, showArea: true },
				polyline: false,
				rectangle: false,
				circle: false,
				circlemarker: false,
				marker: false,
			},
			edit: { featureGroup: drawn, remove: true },
		});
		map.addControl(draw_control);

		map.on(L.Draw.Event.DRAWSTART, () => {
			drawing = true;
		});
		map.on(L.Draw.Event.DRAWSTOP, () => {
			drawing = false;
		});
		map.on(L.Draw.Event.CREATED, (e) => {
			drawing = false;
			drawn.clearLayers();
			drawn.addLayer(e.layer);
			const geojson = e.layer.toGeoJSON();
			const geometry = geojson.geometry || geojson;
			frm.set_value(opts.boundary_field, JSON.stringify(geometry));
			const b = e.layer.getBounds();
			frm.set_value(
				opts.bbox_field,
				[b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]
					.map((v) => Number(v).toFixed(6))
					.join(",")
			);
			const c = b.getCenter();
			if (!_agri_to_num(frm.doc[opts.lat_field]) || !_agri_to_num(frm.doc[opts.lon_field])) {
				set_marker(c);
			}
		});
		map.on(L.Draw.Event.EDITED, (e) => {
			const layers = e.layers.getLayers();
			if (!layers.length) return;
			const layer = layers[0];
			const geojson = layer.toGeoJSON();
			frm.set_value(opts.boundary_field, JSON.stringify(geojson.geometry || geojson));
			const b = layer.getBounds();
			frm.set_value(
				opts.bbox_field,
				[b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]
					.map((v) => Number(v).toFixed(6))
					.join(",")
			);
		});
		map.on(L.Draw.Event.DELETED, () => {
			frm.set_value(opts.boundary_field, "");
			frm.set_value(opts.bbox_field, "");
		});
	});
};

function _agri_to_num(value) {
	const number = Number(value);
	return Number.isFinite(number) ? number : 0;
}

function _agri_parse_json(value) {
	if (!value) return null;
	if (typeof value === "object") return value;
	try {
		return JSON.parse(value);
	} catch (e) {
		return null;
	}
}