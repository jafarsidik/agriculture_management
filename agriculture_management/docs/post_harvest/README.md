# Pasca-Panen & Traceability

DocType untuk melacak hasil panen dari batch, mutu, kemasan, hingga pergerakan
gudang — tanpa menduplikasi mesin stok/akuntansi ERPNext. Inventory dan nilai
ekonomi tetap di ERPNext; modul ini mencatat **identitas lot** dan rantai asal-usul.

| DocType | Fungsi | Field kunci |
|---|---|---|
| **Post Harvest Batch** | lot hasil panen dengan kode traceability | trace_code, harvest_record, farm, farm_plot, crop, season, batch_date, quantity, unit, grade, storage_location, status |
| **Harvest Quality Inspection** | inspeksi mutu/grading per batch | post_harvest_batch, inspection_date, grade, result, moisture, defects, foreign_matter, quality_score, appearance |
| **Packaging Record** | pengemasan batch ke kemasan | post_harvest_batch, packaging_date, status, child **Packaging Item**, total_units, total_qty |
| **Packaging Item** (child) | satu jenis kemasan | package_type, grade, units, qty_per_unit, total_qty, unit, label_code |
| **Storage Location** | master lokasi penyimpanan | location_name, location_code, location_type, farm, warehouse, capacity, suhu, kelembapan, is_active |
| **Storage Movement** | log pergerakan batch antar lokasi | movement_date, direction, post_harvest_batch, from_location, to_location, quantity, unit, reference |
| **Product Traceability** (report) | rekap asal-usul & status kemasan | trace_code, batch, harvest, farm, plot, crop, qty, grade, storage, quality, packages |

## Alur traceability

```
Harvest Record
   └─ Post Harvest Batch (trace_code, qty)
        ├─ Harvest Quality Inspection (grade/mutu)
        ├─ Packaging Record → Packaging Item (kemasan & label)
        └─ Storage Movement (In / Out / Transfer)
```

1. Dari **Harvest Record** buat **Post Harvest Batch**. `farm`/`farm_plot`/
   `crop`/`season`, tanggal panen, kuantitas, dan grade terisi otomatis dari panen.
   `trace_code` dibuat saat insert: `TRC-<YYYYMMDD>-<PHB-####>`.
2. Catat **Harvest Quality Inspection** untuk menentukan grade/hasil mutu.
3. Kemas lewat **Packaging Record**; `total_qty` tiap item = `units × qty_per_unit`,
   total record dihitung otomatis.
4. Catat perpindahan gudang lewat **Storage Movement** (In/Out/Transfer).
5. Buka report **Product Traceability** untuk melihat satu baris per batch beserta
   hasil mutu terakhir dan total kemasan.

## API traceability (QR / mobile)

```python
# by batch name or trace code
frappe.call({
  method: "agriculture_management.field_api.api.traceability.get_traceability",
  args: { trace_code: "TRC-20261215-PHB-0001" },
})
```

Mengembalikan `batch`, `harvest` (termasuk `harvest_lines`), `quality_inspections`,
`packaging` (dengan item), dan `storage_movements`. Akses dicek dengan permission
`Post Harvest Batch`; kategori lain hanya dikembalikan jika role punya izin baca.

## Catatan

- **Tidak ada ledger stok baru**: Storage Movement bersifat logistik/informasi.
  Untuk valuasi & stok resmi gunakan **Stock Entry**/ERPNext lewat Integration Engine.
- **Harvest Quality Inspection** dipisah dari `Quality Inspection` bawaan ERPNext
  agar tidak bentrok; bila perlu, hubungkan lewat Integration Engine.
- Child **Packaging Item** punya controller sendiri (wajib, jika tidak `bench migrate`
  gagal dengan `ImportError`).
- Menu: grup **Pasca-Panen & Traceability** di sidebar + kartu Workspace.
- Patch `ensure_post_harvest_doctypes` memaksa reload DocType + report saat migrate
  dan mencatat kegagalan nyata ke Error Log.