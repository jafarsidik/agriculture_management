frappe.pages["cuaca-advisory"].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({
    parent: wrapper,
    title: __("Cuaca & Advisory"),
    single_column: true,
  });

  const $body = $('<div class="cuaca-advisory" style="padding:16px"></div>').appendTo(page.body);

  const esc = (value) => frappe.utils.escape_html(value === undefined || value === null ? "" : String(value));

  const render = (data) => {
    if (!data || !data.available) {
      const reason = data && data.reason ? data.reason : "unavailable";
      $body.html(
        `<div class="text-muted">${__("Cuaca belum tersedia")} (${esc(reason)}). ` +
          `${__("Atur provider di Agriculture Settings.")}</div>`
      );
      return;
    }

    const current = data.current || {};
    const rows = (data.daily || [])
      .map(
        (d) =>
          `<tr><td>${esc(d.date)}</td><td>${esc(d.temp_min_c)}–${esc(d.temp_max_c)} °C</td>` +
          `<td>${esc(d.rain_probability)}%</td></tr>`
      )
      .join("");
    const advice = (data.advisory || [])
      .map((a) => `<li>${esc(a.label)}</li>`)
      .join("");

    $body.html(
      `<div style="font-size:28px;font-weight:700">${esc(current.temperature_c)} °C</div>` +
        `<div class="text-muted" style="margin-bottom:12px">${esc(current.label || data.provider)}</div>` +
        `<table class="table table-bordered" style="max-width:560px">` +
        `<thead><tr><th>${__("Tanggal")}</th><th>${__("Suhu")}</th><th>${__("Peluang hujan")}</th></tr></thead>` +
        `<tbody>${rows}</tbody></table>` +
        `<ul style="margin-top:12px">${advice}</ul>`
    );
  };

  const load = () => {
    $body.html(`<div class="text-muted">${__("Memuat…")}</div>`);
    frappe.call({
      method: "field_api.api.weather.get_weather",
      callback: (r) => render(r.message),
      error: () =>
        $body.html(`<div class="text-danger">${__("Gagal memuat cuaca.")}</div>`),
    });
  };

  page.add_button(__("Muat ulang"), load, { icon: "refresh" });
  load();
};