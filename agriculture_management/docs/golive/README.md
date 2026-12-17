# Go-Live: Integrasi ERPNext & Import Data

Panduan urutan implementasi agar Agriculture Management siap dipakai produksi.
**ERPNext wajib di site yang sama** (mode `Local`) karena `Employee` dipakai sebagai
master orang (field officer/manager).

## Urutan go-live

1. **Master referensi** (sudah jadi fixture): `Crop Category`, `Soil Type`,
   `Farm Activity Type`, `Farm Input Category`, `Harvest Grade`, `Equipment Category`.
   Tempel lewat `bench --site <site> migrate` (fixtures) atau `import-fixtures`.
2. **Karyawan & role**: buat `Employee` (isi `User ID`), centang **AG Field Officer**
   untuk staf lapangan → profil `AG Field Officer` + Role `AG Field Officer` otomatis.
   Manager/owner diberi Role `AG Manager`.
3. **Master inti**: `Farm`, `Farm Plot`, `Crop`, `Crop Season`, `Farm Input`,
   `Farm Equipment`, `Farm Worker` (lihat template import di bawah).
4. **Integrasi ERPNext**: isi `Agriculture Settings` (mode `Local`), klik
   **Test ERPNext**, lalu aktifkan rule di `Integration Configuration`.
5. **Uji 1 dokumen**: submit satu `Farm Purchase Order` → cek **Integration Dashboard**
   (status sukses/gagal, log, external reference).
6. **Aktifkan otomatis**: set `integration_mode` = `Automatic`/`Hybrid` bila sudah yakin.

## Checklist integrasi ERPNext

- [ ] ERPNext terpasang di **site yang sama**; `Agriculture Settings › ERPNext`
      `erpnext_auth_method = Local`, `erpnext_site_url` kosong.
- [ ] `enable_integrations = 1`, `integration_mode` sesuai (Manual dulu).
- [ ] Isi `erpnext_default_company` dan `erpnext_default_warehouse`.
- [ ] **Item mapping**: `Farm Input.erpnext_item` (untuk PO/Stock) dan
      `Crop.erpnext_item` (untuk Sales).
- [ ] **Akun Journal Entry** (untuk `Farm Expense`): `expense_account`, `credit_account`,
      opsional `cost_center`.
- [ ] **Aset** (untuk `Farm Equipment`): `item_code`, `location`, `asset_category`.
- [ ] Tombol **Test ERPNext** hijau.
- [ ] Uji per rule: Purchase Order, Sales Order, Journal Entry, Stock Entry, Asset.
- [ ] Target dibuat **Draft** (aman); `auto_submit` hanya bila tanpa approval.

## Template import (Frappe Data Import)

Buka **Data Import → New**, pilih doctype, unggah CSV/Excel. Urutan disarankan:
Crop Category → Crop → Farm → Farm Plot → Crop Season → Farm Input → Farm Worker → Farm Equipment.

| Doctype | Kolom inti (header CSV) |
|---|---|
| `Crop Category` | `category_name` |
| `Crop` | `crop_name`, `crop_category`, `growth_duration`, `expected_yield`, `yield_unit`, `erpnext_item` |
| `Farm` | `farm_name`, `farm_code`, `province`, `location`, `total_area`, `farm_type`, `status`, `perizinan` |
| `Farm Plot` | `plot_name`, `plot_code`, `farm`, `area`, `plot_status`, `irrigation_type`, `target_plants` |
| `Crop Season` | `farm`, `year`, `season_type`, `start_date`, `end_date`, `status`, `budget`, `target_plants` |
| `Farm Input` | `input_name`, `input_code`, `input_category`, `input_type`, `default_uom`, `unit_price`, `min_stock`, `erpnext_item` |
| `Farm Worker` | `worker_name`, `worker_code`, `worker_type`, `daily_wage_rate`, `assigned_farm`, `status` |
| `Farm Equipment` | `equipment_name`, `equipment_code`, `category`, `purchase_value`, `status`, `maintenance_interval` |

Catatan:
- Kolom **Link** diisi dengan **nama dokumen** (mis. `farm` = nama `Farm`, bukan `farm_name`).
- Untuk `Farm Plot` boundary (GeoJSON) sulit lewat CSV — gambar lewat WebGIS
  (**Edit batas plot**) setelah import.
- Jalankan **Data Import** per doctype mengikuti urutan di atas agar relasi sudah ada.

## Verifikasi setelah go-live

- **Reporting** → `Farm Management Summary`, `Land Utilization`, `Planting Register`.
- **WebGIS** → layer `Farm`, `Farm Plot`, `Titik Tanam`.
- **Mobile** → login field officer, unduh bundel, catat satu kegiatan → sinkron.
- **Integrasi** → Integration Dashboard (sukses/gagal, log, external refs).
