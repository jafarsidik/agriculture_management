// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.ui.form.on("Agriculture Settings", {
	refresh(frm) {
		toggle_erpnext(frm);
		toggle_greencore(frm);
	},
	erpnext_auth_method(frm) {
		toggle_erpnext(frm);
	},
	greencore_auth_method(frm) {
		toggle_greencore(frm);
	},
});

// ERPNext: Local (site yang sama, default) atau API Key untuk remote.
function toggle_erpnext(frm) {
	const remote = frm.doc.erpnext_auth_method === "API Key";
	frm.toggle_display(["erpnext_site_url", "erpnext_api_key", "erpnext_api_secret"], remote);
	frm.toggle_reqd("erpnext_site_url", remote);
}

// GreenCore: Local (site yang sama) tidak butuh URL/kredensial.
function toggle_greencore(frm) {
	const remote = frm.doc.greencore_auth_method !== "Local";
	frm.toggle_display(
		["greencore_base_url", "greencore_api_key", "greencore_api_secret"],
		remote
	);
	frm.toggle_reqd("greencore_base_url", remote);
}
