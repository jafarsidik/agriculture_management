# Design — Konsolidasi Rehab DAS ke Agriculture Management (WebGIS-first)

**Tanggal:** 2026-12-13 · **Status:** disetujui · **App:** `agriculture_management`

## 1. Intent & why

Menggabungkan modul Rehab DAS (Geotag DAS) ke Agriculture Management sehingga tinggal
**satu app, satu modul Frappe, satu layar utama: WebGIS**. Modul Rehab DAS dihapus. Client
mobile surveyor mengambil foto + mengirim geotag tanaman yang tampil dan divalidasi dari
peta.

Alasan: menyederhanakan produk jadi satu domain (pertanian), menghilangkan duplikasi dua
model data (Blok/Petak vs Farm/Farm Plot), dan menjadikan peta sebagai pintu masuk data
lapangan.

## 2. Goals

1. Satu modul Frappe **`Agriculture Management`**; modul `Rehab DAS` dihapus.
2. Frontend = **WebGIS saja** (tanpa menu SK IPPKH & dashboard).
3. Peta menampilkan layer: **Farm, Farm Plot, Plant Geotag (+foto), Waypoint, Device**.
4. Model canonical = Agriculture (Farm/Farm Plot/Crop) + geometri + pipeline capture.
5. Mobile **tetap login**; tambah input **server URL** saat install + **device id**;
   device muncul di peta.
6. Doctype tak terpakai dihapus (migrasi cukup level skema).

## 3. Non-goals / Anti-goals

**Non-goals:**
- Menambah fitur operasional farm baru.
- Menulis ulang pipeline capture offline di mobile.
- Menyentuh chart "Rehab DAS" di app `greencore` (domain berbeda, sustainability).

**Anti-goals:**
- Dua model paralel permanen (Blok/Petak vs Farm/Farm Plot).
- Kehilangan jejak legalitas IPPKH bila klien beroperasi di kawasan hutan.
- Memutus kontrak mobile tanpa rilis bersamaan.

## 4. Constraints

- Frappe 15/16 + ERPNext 16, MariaDB, Python 3.10+.
- Kontrak API mobile namespace `geotag_das.api.*` (via `override_whitelisted_methods`),
  doctype sync `"Plant Geotag"`.
- SPA Vue 3 + MapLibre + frappe-ui; route sekarang `/geotag-das/`.
- Farm/Farm Plot belum punya geometri (hanya lat/long titik). Blok/Petak punya
  `boundary` (JSON) + `bbox`.

## 5. Approaches considered

1. **Rebrand cepat** — ditolak (goal "tanpa rehab das" tak tercapai).
2. **Serap penuh ke Agriculture** — **DIPILIH**.
3. **Serap bertahap** — dipakai sebagai *urutan eksekusi* dari pendekatan #2.

## 6. Keputusan terkunci

- Migrasi **level skema** saja (bench kosong, tidak ada data produksi).
- Client & server **rilis bersamaan (lockstep)** → rename kontrak boleh bersih.
- **`Perizinan` doctype berdiri sendiri** + link `Farm.perizinan` (satu izin → banyak Farm).
  Rantai legalitas `Plant Geotag` ditelusuri lewat Farm (cukup, tanpa link izin langsung).
- `Plant Geotag` dibangun **native** (tidak lagi bergantung Custom Field lama yang hilang
  di repo: `Tanaman.client_uuid`, `Foto Tanaman.sha256`, `Jenis Tanaman.max_distance_m`,
  `Device.reason`, `Sesi Surveyor.client_uuid`).
- `Penugasan` & `Export Job` diarahkan ke **Farm** (bukan SK).
- Layer Device ambil posisi dari `Titik Track` terakhir (pakai ulang `get_surveyor_live`).

## 7. Model data target (canonical: Agriculture Management)

| Lama (Rehab DAS) | Baru | Catatan |
|---|---|---|
| Blok | **Farm** | + `boundary` (GeoJSON), `bbox`, `perizinan` (Link) |
| Petak | **Farm Plot** | + `boundary`, `bbox` |
| Jenis Tanaman | **Crop** | + `kategori` (Kayu Keras / Cepat Tumbuh / MPTS) |
| Tanaman + Foto Tanaman | **Plant Geotag** (baru) + child `Foto Tanaman` | lihat field di bawah |
| Surveyor, Device, Penugasan, Sesi Surveyor, Titik Track, Waypoint | dipertahankan | `Penugasan.farm` (Link Farm) |
| Share WebGIS, Export Job | dipertahankan | `Export Job.farm` (ganti dari `sk_rehab_das`) |
| SK IPPKH | **Perizinan** (baru, kecil) | nomor_sk, tanggal, jenis, entitas, luas_ha, file_sk, keterangan |
| SK Rehab DAS | field legal di **Farm** / lewat `Perizinan` | |
| Kegiatan, Rencana Progres | dilebur ke target **Crop Season** | target/realisasi |
| **Ticketing** | **dihapus** | |

**`Plant Geotag`** (doctype baru):
`kode` (autoname), `farm_plot` (Link, reqd), `crop` (Link), `kondisi`
(Baik/Tumbuh/Sedang/Mati), `status_validasi` (Perlu Review/Disetujui/Ditolak),
`latitude`, `longitude`, `waktu_tanam` (Datetime), `device` (Link Device),
`client_uuid` (Data, unik), `foto` (Table Foto Tanaman).

**`Foto Tanaman`** (child, dipertahankan): `foto`, `keterangan`, `waktu`,
`longitude`, `latitude`, `client_uuid`, `sha256`.

**`Device`**: `device_id`, `surveyor`, `status`, `info`, + `reason`.

**Dihapus:** SK IPPKH, SK Rehab DAS, Blok, Petak, Jenis Tanaman, Kegiatan,
Rencana Progres, Ticketing.

## 8. WebGIS (frontend)

- **Satu layar peta.** Route SPA di-rebrand → `/agriculture-management/`
  (judul "WebGIS Pertanian"); update `APP_BASE`, `www/`, `hooks.website_route_rules`,
  Dock. *(call: bisa tetap `/geotag-das/` bila diinginkan)*
- **Layer:** Farm (polygon fill), Farm Plot (garis polygon), Plant Geotag (titik, warna
  per `kondisi`), Waypoint, Device (posisi terakhir).
- **Dipertahankan:** LayerPanel, BasemapSwitch, MeasureTool, CursorCoord, SearchBox
  (cari Farm/Plot), SpatialQuery, NdviPanel, Legend, FeaturePanel (+foto), MapPopup,
  ReviewDialog (validasi Plant Geotag), WaypointDialog, peta publik `/share/:token`.
- **Dihapus dari SPA:** dashboard, entitas, sk-ippkh, sk-rehab(list+detail), surveyor
  (→panel device), laporan (→tombol ekspor), monitoring (→layer Device), ticketing.
- **API:** tulis ulang `gis.py` `LAYER_FIELDS` → Farm/Farm Plot/Plant Geotag/Waypoint/Device;
  sesuaikan `get_feature_detail`.

## 9. Mobile (lockstep)

- Tetap: Login (username/password) → DevicePending → Dashboard.
- Baru: **layar pertama input server URL** (disimpan di secure store, ganti env build-time),
  lalu login, lalu `device_id` → device terdaftar & muncul di layer Device.
- `get_bundle` → farms/plots/crops (bukan SK/blok/petak/jenis).
- `sync_batch` payload `farm_plot_id`/`crop_id`; doctype tetap `"Plant Geotag"`.
- Client & server naik versi bersamaan.

## 10. Sidebar / Dock / Workspace / Hooks

- **Dock:** hapus item `Rehab DAS`; simpan **WebGIS** (URL baru) + workspace admin
  **Data & Master**.
- **Sidebar desk:** satukan item relevan — `Peta & Wilayah` (Farm, Farm Plot, Plant Geotag,
  Waypoint), `Lapangan` (Surveyor, Device, Penugasan, Sesi), `WebGIS` (Share, Export),
  `Transaksi`, `Master Data`, `Setup`. Buang SK IPPKH/SK Rehab/Blok/Petak/Jenis
  Tanaman/Kegiatan/Ticketing; tambah **Perizinan**.
- **Workspace:** lebur kartu workspace `Rehab DAS` ke `Agriculture Management`;
  **hapus** workspace `Rehab DAS`; kartu dashboard dibuat minimal.
- **Desktop icon:** label "Agriculture" tetap → workspace Agriculture Management.
- **Hooks:** `modules.txt` (buang Rehab DAS), `add_to_apps_screen` route,
  `website_route_rules`, `override_whitelisted_methods`.

## 11. Migrasi & penghapusan (skema)

Patch: buat doctype/field baru (`Plant Geotag`, `Perizinan`, `boundary`/`bbox`/`perizinan`),
pindahkan doctype yang dipertahankan ke modul Agriculture Management, re-point
`Penugasan.farm` & `Export Job.farm`, lalu drop doctype lama. Tidak ada ETL data.

## 12. Serahkan ke builder (kecil)

- Nama `Surveyor` dipertahankan (bukan rename ke Field Officer).
- Pertahankan fitur Share (peta publik) & Export.
- Tambah layer opsional Crop/Planting/Harvest bila diminta.
- Namespace API tetap `geotag_das.api.*` atau rename (default: tetap).
- Route SPA `/agriculture-management/`.
