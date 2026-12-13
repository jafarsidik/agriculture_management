# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

"""Buat/perbarui halaman dokumentasi (Web Page) Agriculture Management.

Jalankan:
    bench --site dev16.local execute agriculture_management.demo.seed_docs.run

Route sengaja top-level (`/dokumentasi-agriculture`) agar tidak tertutup
route wildcard SPA `/agriculture-management/<path>`.
"""

import frappe

ROUTE = "dokumentasi-agriculture"
TITLE = "Dokumentasi Agriculture Management"

HTML = """
<div style="max-width:900px;margin:0 auto;line-height:1.6;color:#1f2937">
  <p style="background:#ecfdf5;border:1px solid #a7f3d0;border-radius:8px;padding:12px 16px">
    Panduan singkat penggunaan <b>Agriculture Management</b> — WebGIS pertanian,
    manajemen kebun/plot, transaksi produksi, dan aplikasi mobile surveyor.
  </p>

  <h2>1. Akses &amp; Login</h2>
  <ul>
    <li>Buka <code>/agriculture-management</code> lalu login dengan akun Frappe.</li>
    <li>Halaman utama adalah peta di <code>/agriculture-management/webgis</code>.</li>
    <li>Menu data master &amp; transaksi tersedia di sidebar Desk app <b>Agriculture Management</b>.</li>
  </ul>

  <h2>2. Tata Letak WebGIS</h2>
  <ul>
    <li><b>Panel kiri</b>: Layer (dengan legenda, opasitas, Zoom) dan Filter.</li>
    <li><b>Peta</b>: basemap, ukur, kursor koordinat, lokasi saya, reset tampilan.</li>
    <li><b>Panel Data / popup</b>: detail fitur yang diklik + tombol validasi.</li>
  </ul>

  <h2>3. Layer</h2>
  <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;width:100%">
    <thead style="background:#f3f4f6"><tr><th>Layer</th><th>Isi</th></tr></thead>
    <tbody>
      <tr><td>Farm</td><td>Batas kebun + status</td></tr>
      <tr><td>Farm Plot</td><td>Batas plot dalam kebun</td></tr>
      <tr><td>Titik Tanam (Plant Geotag)</td><td>Titik hasil capture + kondisi &amp; validasi</td></tr>
      <tr><td>Waypoint</td><td>Patok/penanda lapangan (read-only)</td></tr>
      <tr><td>Perangkat</td><td>Posisi terakhir device surveyor</td></tr>
      <tr><td>Posisi Surveyor (live)</td><td>Posisi surveyor bila tersedia</td></tr>
    </tbody>
  </table>
  <p>Centang layer untuk menampilkan; atur opasitas lewat slider; klik <b>Zoom</b> untuk memusatkan ke sebaran data layer.</p>

  <h2>4. Filter</h2>
  <ul>
    <li><b>Cari Farm</b> (nama/kode) lalu pilih untuk memusatkan peta.</li>
    <li>Pilih <b>Farm</b>, <b>Status farm</b>, <b>Kondisi</b>, <b>Validasi</b>, <b>Crop</b>, <b>Provinsi</b>, <b>Lokasi</b>.</li>
  </ul>

  <h2>5. Detail Fitur &amp; Validasi</h2>
  <ol>
    <li>Klik fitur di peta (plot/tanaman/waypoint) → panel <b>Data</b> menampilkan detail.</li>
    <li>Untuk <b>Titik Tanam</b>, pengguna dengan izin <i>review</i> melihat tombol <b>Setujui</b>/<b>Tolak</b>.</li>
    <li>Status validasi tersimpan dan tercatat di timeline dokumen.</li>
  </ol>

  <h2>6. Alat Peta</h2>
  <ul>
    <li><b>Basemap</b>: OSM / Satelit / Kosong.</li>
    <li><b>Ukur</b>: 2 titik = jarak, 3+ titik = luas.</li>
    <li><b>Kursor</b>: koordinat lng/lat.</li>
    <li><b>Lokasi saya</b> &amp; <b>Layar penuh</b>.</li>
  </ul>

  <h2>7. Peta Publik (Share WebGIS)</h2>
  <p>Bagikan peta read-only lewat tautan <code>/share/&lt;token&gt;</code>. Contoh data demo: <code>/share/demo-semangka-melon</code>.</p>

  <h2>8. Data Master &amp; Transaksi (Desk)</h2>
  <p>Sidebar <b>Peta &amp; Wilayah</b> (Farm, Farm Plot, Plant Geotag, Waypoint), <b>Lapangan</b> (Surveyor, Device, Penugasan, Sesi), <b>WebGIS &amp; Legalitas</b> (Share WebGIS, Export, Perizinan), <b>Transaksi</b>, <b>Master Data</b>, <b>Setup</b>.</p>

  <h2>9. Aplikasi Mobile Surveyor</h2>
  <ol>
    <li>Install aplikasi, isi <b>URL server</b>.</li>
    <li>Login (username/password), daftarkan <b>device id</b>.</li>
    <li>Setujui device di halaman Surveyor/Device (jika diperlukan).</li>
    <li>Ambil foto tanaman → masuk antrean → sinkron → titik muncul di layer <b>Titik Tanam</b>.</li>
  </ol>

  <h2>10. Data Demo</h2>
  <ul>
    <li>Studi kasus <b>Semangka &amp; Melon Jawa Barat</b> (Indramayu, Subang, Majalengka, Cianjur, Garut).</li>
    <li>Seed: <code>bench --site dev16.local execute agriculture_management.demo.seed_semangka_melon.run</code></li>
    <li>Cari mis. <b>“Kebun Semangka Indramayu”</b> di WebGIS.</li>
  </ul>

  <h2>11. Peran &amp; Izin</h2>
  <ul>
    <li><b>Surveyor</b>: menulis data lapangan.</li>
    <li><b>Admin / Master Admin</b>: menulis &amp; validasi.</li>
    <li><b>Konsultan / Management</b>: hanya baca.</li>
  </ul>

  <h2>12. Endpoint API (ringkas)</h2>
  <ul>
    <li><code>geotag_das.api.gis.get_features</code>, <code>get_feature_detail</code>, <code>review_validation</code>, <code>get_devices</code></li>
    <li><code>geotag_das.api.mobile.*</code> (bundle, sync_batch, upload_photo)</li>
    <li><code>geotag_das.api.share.get_public_view</code>/<code>get_public_features</code></li>
  </ul>
</div>
"""


def run():
	existing = frappe.db.get_value("Web Page", {"route": ROUTE}, "name")
	if existing:
		doc = frappe.get_doc("Web Page", existing)
	else:
		doc = frappe.get_doc({"doctype": "Web Page", "route": ROUTE})

	doc.title = TITLE
	doc.published = 1
	doc.show_title = 1
	doc.content_type = "HTML"
	doc.main_section_html = HTML
	doc.save(ignore_permissions=True)
	frappe.db.commit()
	print(f"Dokumentasi siap di /{ROUTE}")