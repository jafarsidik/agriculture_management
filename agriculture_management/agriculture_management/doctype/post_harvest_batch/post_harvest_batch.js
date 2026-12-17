// Copyright (c) 2026, Jafar Sidik and contributors
// For license information, please see license.txt

frappe.ui.form.on("Post Harvest Batch", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Cetak Label QR"), () => {
			frappe.call({
				method: "agriculture_management.field_api.api.traceability.get_label",
				args: { batch: frm.doc.name },
				callback(r) {
					if (r.message) open_trace_label(r.message);
				},
			});
		});
	},
});

function open_trace_label(d) {
	const win = window.open("", "_blank");
	if (!win) {
		frappe.msgprint(__("Izinkan pop-up untuk mencetak label."));
		return;
	}
	const rows = [
		["Crop", d.crop],
		["Kebun", d.farm],
		["Petak", d.farm_plot],
		["Panen", d.harvest_date],
		["Qty", `${d.quantity} ${d.unit}`],
		["Grade", d.grade],
	]
		.filter(([, v]) => v)
		.map(([k, v]) => `<tr><td>${k}</td><td><b>${v}</b></td></tr>`)
		.join("");
	win.document.write(`<!doctype html><html><head><meta charset="utf-8">
<title>${d.trace_code}</title>
<style>
  body{font-family:Arial,Helvetica,sans-serif;margin:12px;color:#111}
  .label{width:320px;border:1px solid #111;border-radius:8px;padding:12px;text-align:center}
  h2{margin:0 0 4px;font-size:18px}
  .code{font-size:15px;font-weight:700;letter-spacing:.5px;margin-bottom:8px}
  img{width:140px;height:140px}
  table{width:100%;border-collapse:collapse;font-size:12px;margin-top:8px}
  td{padding:2px 4px;border-bottom:1px solid #eee;text-align:left}
  td:first-child{color:#555;width:40%}
</style></head><body>
<div class="label">
  <h2>Agriculture Traceability</h2>
  <div class="code">${d.trace_code || d.batch}</div>
  ${d.qr ? `<img src="${d.qr}" alt="QR ${d.trace_code}">` : ""}
  <table>${rows}</table>
  <p style="font-size:10px;color:#777;margin:6px 0 0">Batch ${d.batch}</p>
</div>
<script>window.onload=function(){window.print()}</script>
</body></html>`);
	win.document.close();
	win.focus();
}


// Link filters: farm -> plot -> harvest_record
frappe.ui.form.on("Post Harvest Batch", {
	setup(frm) {
		frm.set_query("farm_plot", () => ({ filters: { farm: frm.doc.farm } }));
		frm.set_query("harvest_record", () => ({ filters: { farm_plot: frm.doc.farm_plot } }));
	},
	farm(frm) {
		frm.set_value("farm_plot", null);
		frm.set_value("harvest_record", null);
	},
	farm_plot(frm) {
		frm.set_value("harvest_record", null);
	},
});
