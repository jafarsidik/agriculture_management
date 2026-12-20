// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.ui.form.on("Farm Plot", {
	refresh(frm) {
		if (frappe.agriculture && frappe.agriculture.render_map_picker) {
			frappe.agriculture.render_map_picker(frm, {
				map_field: "map_picker_html",
				lat_field: "latitude",
				lon_field: "longitude",
				boundary_field: "boundary",
				bbox_field: "bbox",
				farm_field: "farm",
			});
		}
	},

	farm(frm) {
		if (frappe.agriculture && frappe.agriculture.render_map_picker) {
			frappe.agriculture.render_map_picker(frm, {
				map_field: "map_picker_html",
				lat_field: "latitude",
				lon_field: "longitude",
				boundary_field: "boundary",
				bbox_field: "bbox",
				farm_field: "farm",
			});
		}
	},
});