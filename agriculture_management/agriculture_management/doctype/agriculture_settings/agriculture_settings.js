// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.ui.form.on("Agriculture Settings", {
	refresh(frm) {
		toggle_greencore(frm);
	},
	greencore_auth_method(frm) {
		toggle_greencore(frm);
	},
});

// GreenCore: Local (site yang sama) tidak butuh URL/kredensial.
function toggle_greencore(frm) {
	const remote = frm.doc.greencore_auth_method !== "Local";
	frm.toggle_display(
		["greencore_base_url", "greencore_api_key", "greencore_api_secret"],
		remote
	);
	frm.toggle_reqd("greencore_base_url", remote);
}