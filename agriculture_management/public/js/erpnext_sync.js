// Copyright (c) 2026, Jafar Sidik and contributors
// Status & tombol kirim/retry ERPNext di doctype sumber.

frappe.provide("frappe.agriculture");

(function () {
	const DOCTYPES = [
		"Farm Purchase Order",
		"Farm Sales Order",
		"Farm Expense",
		"Input Stock Record",
		"Farm Equipment",
	];

	DOCTYPES.forEach((doctype) => {
		frappe.ui.form.on(doctype, {
			refresh(frm) {
				if (frm.doc.docstatus === 2) return;
				const status = frm.doc.erpnext_sync_status || "Belum Terkirim";
				const target = frm.doc.erpnext_target;
				const message = frm.doc.erpnext_sync_message;

				let changed = false;
				if (status === "Terkirim" && frm.doc.erpnext_sync_time && frm.doc.modified) {
					try {
						changed =
							frappe.datetime.str_to_obj(frm.doc.modified) >
							frappe.datetime.str_to_obj(frm.doc.erpnext_sync_time);
					} catch (e) {
						changed = false;
					}
				}

				if (status === "Terkirim" && changed) {
					frm.set_intro(
						__("Ada perubahan setelah sync terakhir. Klik Update ke ERPNext."),
						"orange"
					);
				} else if (status === "Terkirim") {
					frm.set_intro(
						__("Sudah terkirim ke ERPNext") + (target ? `: ${target}` : ""),
						"green"
					);
				} else if (status === "Gagal") {
					frm.set_intro(
						__("Gagal terkirim ke ERPNext") + (message ? `: ${message}` : ""),
						"red"
					);
				} else if (status === "Menunggu") {
					frm.set_intro(__("Sedang dalam antrean kirim ke ERPNext…"), "orange");
				}

				const meta = frappe.get_meta(doctype);
				const submittable = !!meta.is_submittable;
				const can_send = !submittable || frm.doc.docstatus === 1;
				const can_button =
					status === "Belum Terkirim" ||
					status === "Gagal" ||
					(status === "Terkirim" && changed);
				if (can_send && can_button) {
					const label =
						status === "Gagal"
							? __("Retry Kirim ke ERPNext")
							: status === "Terkirim"
							? __("Update ke ERPNext")
							: __("Kirim ke ERPNext");
					frm.add_custom_button(
						label,
						() => {
							frappe.call({
								method: "agriculture_management.agriculture_integration.api.send_document",
								args: { doctype: frm.doc.doctype, docname: frm.doc.name },
								freeze: true,
								freeze_message: __("Mengantrekan ke ERPNext…"),
								callback: () => {
									frappe.show_alert({
										message: __("Dokumen masuk antrean kirim ke ERPNext."),
										indicator: "green",
									});
									frm.reload_doc();
								},
							});
						},
						__("ERPNext")
					);
				}
				if (status === "Terkirim") {
					frm.add_custom_button(
						__("Refresh Status"),
						() => frm.reload_doc(),
						__("ERPNext")
					);
				}
			},
		});
	});
})();