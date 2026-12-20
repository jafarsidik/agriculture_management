frappe.pages["integration-dashboard"].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({
    parent: wrapper,
    title: __("Integration & Automation"),
    single_column: true,
  });

  const $body = $('<div class="integration-dashboard" style="padding:16px"></div>').appendTo(page.body);

  const esc = (v) => frappe.utils.escape_html(v === undefined || v === null ? "" : String(v));

  const card = (label, value, tone) =>
    `<div style="display:inline-block;min-width:150px;margin:6px;padding:12px;border:1px solid #d1d8dd;border-radius:8px">
       <div class="text-muted" style="font-size:12px">${esc(label)}</div>
       <div style="font-size:20px;font-weight:700;color:${tone || "#36414c"}">${esc(value)}</div>
     </div>`;

  const render = (d) => {
    const errors = (d.recent_errors || [])
      .map(
        (e) =>
          `<tr><td>${esc(e.integration_configuration)}</td><td>${esc(e.source_doctype)} ${esc(e.source_document)}</td>` +
          `<td>${esc(e.error_message)}</td><td>${esc(e.execution_timestamp)}</td></tr>`
      )
      .join("");

    $body.html(
      `<div style="margin-bottom:8px">` +
        `<b>${__("Integrations")}:</b> ERPNext ${d.enable_erpnext_integration ? "ON" : "OFF"} · ` +
        `HRMS ${d.enable_hrms_integration ? "ON" : "OFF"}</div>` +
        card("ERPNext", `${d.erpnext.enabled ? "ON" : "OFF"} · ${d.erpnext.status}`, d.erpnext.enabled ? "#1b6b3a" : "#b3261e") +
        card("GreenCore", `${d.greencore.enabled ? "ON" : "OFF"} · ${d.greencore.status}`, d.greencore.enabled ? "#1b6b3a" : "#b3261e") +
        card("Rules (enabled/total)", `${d.configurations.enabled}/${d.configurations.total}`) +
        card("Antrean", d.queue.Queued + d.queue.Processing) +
        card("Sukses", d.queue.Success, "#1b6b3a") +
        card("Gagal", d.queue.Failed + d.queue.Dead, "#b3261e") +
        card("External Refs", d.references) +
        `<h4 style="margin-top:16px">${__("Error terbaru")}</h4>` +
        `<table class="table table-bordered"><thead><tr><th>Rule</th><th>Sumber</th><th>Error</th><th>Waktu</th></tr></thead>` +
        `<tbody>${errors || `<tr><td colspan="4" class="text-muted">Tidak ada</td></tr>`}</tbody></table>`
    );
  };

  const load = () => {
    $body.html(`<div class="text-muted">${__("Memuat…")}</div>`);
    frappe.call({
      method: "agriculture_management.agriculture_integration.api.get_dashboard",
      callback: (r) => render(r.message || {}),
      error: () => $body.html(`<div class="text-danger">${__("Gagal memuat dashboard.")}</div>`),
    });
  };

  page.add_button(__("Test ERPNext"), () => testProvider("ERPNext"), { icon: "plug" });
  page.add_button(__("Test GreenCore"), () => testProvider("GreenCore"), { icon: "plug" });
  page.add_button(__("Sync Now"), openRunDialog, { icon: "refresh" });
  page.add_button(__("Retry Failed"), () => {
    frappe.call({
      method: "agriculture_management.agriculture_integration.api.retry_failed_now",
      callback: (r) => {
        frappe.show_alert({ message: __("{0} item diantrekan ulang", [(r.message && r.message.count) || 0]), indicator: "green" });
        load();
      },
    });
  }, { icon: "retry" });
  page.add_button(__("Buka Settings"), () => frappe.set_route("Form", "Agriculture Settings"), { icon: "setting" });
  page.add_button(__("Lihat Log"), () => frappe.set_route("List", "Integration Log"), { icon: "list" });
  page.add_button(__("Mapping Items"), () => {
    frappe.call({
      method: "agriculture_management.agriculture_integration.api.get_mapping_status",
      callback: (r) => {
        const m = r.message || {};
        const fi = m.farm_inputs || {};
        const cr = m.crops || {};
        frappe.msgprint({
          title: __("Mapping ke ERPNext Item"),
          message:
            `Farm Input: <b>${fi.unmapped || 0}</b> / ${fi.total || 0} belum dipetakan<br>` +
            `Crop: <b>${cr.unmapped || 0}</b> / ${cr.total || 0} belum dipetakan<br>` +
            (m.erpnext_available ? "" : `<span class="text-danger">ERPNext Item tidak tersedia.</span>`) +
            `<br><br><span class="text-muted">Isi field erpnext_item di Farm Input/Crop, atau jalankan auto-map lewat API <code>auto_map_items</code>.</span>`,
          indicator: fi.unmapped || cr.unmapped ? "orange" : "green",
        });
      },
    });
  }, { icon: "link-url" });

  function testProvider(provider) {
    frappe.call({
      method: "agriculture_management.agriculture_integration.api.test_connection",
      args: { provider },
      freeze: true,
      callback: (r) => {
        const m = r.message || {};
        frappe.show_alert({ message: m.message || "-", indicator: m.ok ? "green" : "red" });
        load();
      },
    });
  }

  function openRunDialog() {
    frappe.call({
      method: "frappe.client.get_list",
      args: {
        doctype: "Integration Configuration",
        filters: { enabled: 1 },
        fields: ["name", "integration_name", "source_doctype"],
        limit_page_length: 100,
      },
      callback: (r) => {
        const rules = r.message || [];
        if (!rules.length) {
          frappe.msgprint(__("Belum ada rule aktif."));
          return;
        }
        const d = new frappe.ui.Dialog({
          title: __("Sync Now (Manual)"),
          fields: [
            {
              fieldname: "configuration",
              fieldtype: "Select",
              label: __("Rule"),
              options: rules.map((x) => x.name),
              reqd: 1,
              change: () => refreshDocs(),
            },
            { fieldname: "source_document", fieldtype: "Link", label: __("Dokumen Sumber"), options: "", reqd: 1 },
          ],
          primary_action_label: __("Jalankan"),
          primary_action(values) {
            frappe.call({
              method: "agriculture_management.agriculture_integration.api.run_now",
              args: values,
              callback: () => {
                frappe.show_alert({ message: __("Diantrekan."), indicator: "green" });
                d.hide();
                load();
              },
            });
          },
        });
        const ruleMap = Object.fromEntries(rules.map((x) => [x.name, x.source_doctype]));
        function refreshDocs() {
          const selected = d.get_value("configuration");
          const dt = ruleMap[selected];
          d.fields_dict.source_document.df.options = dt;
          d.fields_dict.source_document.refresh();
        }
        d.show();
        d.set_value("configuration", rules[0].name);
        refreshDocs();
      },
    });
  }

  load();
};