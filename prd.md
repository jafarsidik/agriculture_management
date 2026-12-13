# PRD — Agriculture Management Module

Oct 12, 2026 · @JF

## 1. Overview & Objectives

Agriculture Management adalah modul Frappe yang menyediakan sistem manajemen operasional pertanian end-to-end — dari pencatatan aktivitas lahan, absensi tenaga kerja, penggunaan input & alat berat, hingga analisis biaya produksi dan yield panen.

**Tujuan utama:**

- Memberikan visibilitas biaya produksi per hektar dan per kilogram secara real-time
- Menghilangkan pencatatan manual yang tersebar di spreadsheet terpisah
- Menghasilkan data yang akurat sebagai dasar keputusan manajerial (harga jual, alokasi lahan, efisiensi input)
- Menyediakan audit trail yang lengkap dan aman dari submit hingga cancel

**Latar belakang:** Modul ini dikembangkan di atas Frappe 15 dengan pola DocType standar, dapat diintegrasikan ke dalam GreenCore Executive Hub atau berdiri sebagai aplikasi mandiri untuk klien di sektor agribisnis.

## 2. Target Users & Personas

| Persona | Jabatan | Kebutuhan Utama |
| --- | --- | --- |
| Farm Manager | Manajer Kebun / Kepala Produksi | Pantau biaya aktual vs anggaran per lahan/musim, approval aktivitas |
| Field Supervisor | Mandor / Pengawas Lapangan | Input aktivitas harian, absensi, konsumsi input & BBM |
| Finance / Cost Analyst | Staf Keuangan | Laporan cost sheet, margin, ROI per musim tanam |
| HR / Payroll | Staf HRD | Rekap kehadiran, hitung upah & lembur, validasi duplikasi |
| Executive / Direktur | Pimpinan Perusahaan | Dashboard ringkas: yield, revenue, profit margin per farm |
| System Admin | IT / Developer | Konfigurasi master data, permission, integrasi modul |

## 3. Scope & Modules

Modul ini terdiri dari enam sub-sistem yang saling terhubung:

**3.1 Farm Activity Management** Pencatatan aktivitas lahan (tanam, pemupukan, penyemprotan, panen, dll). Setiap aktivitas memiliki child table untuk tenaga kerja (workers), input pertanian (inputs\_used), dan alat berat (equipment\_used). Kalkulasi durasi, biaya tenaga kerja, input, dan alat dilakukan otomatis saat validasi.

**3.2 Labor Attendance** Absensi harian tenaga kerja lapangan. Otomatis menarik hourly\_rate dari master Farm Worker, menghitung jam kerja dari check-in/check-out, dan kalkulasi upah reguler + lembur. Validasi duplikasi per worker per tanggal.

**3.3 Input Stock Management** Pencatatan stok bahan pertanian (pupuk, pestisida, benih). Saat Farm Activity di-submit, sistem otomatis membuat Input Stock Record (Out) dan memvalidasi kecukupan stok. Pembatalan aktivitas otomatis mereverse stock record.

**3.4 Equipment Management** Pencatatan penggunaan dan perawatan alat berat. Jam pemakaian diakumulasikan ke Farm Equipment master. Equipment Maintenance mencatat biaya servis yang dikapitalisasi ke cost sheet.

**3.5 Harvest & Yield Recording** Pencatatan hasil panen per lahan, musim, dan jenis tanaman (total\_net\_weight, total\_value). Data yield digunakan sebagai denominator perhitungan cost per kg.

**3.6 Farm Cost Sheet** Dokumen agregasi biaya produksi otomatis: menarik data dari semua sub-sistem di atas, menghitung total\_cost, cost\_per\_ha, cost\_per\_kg, gross\_profit, profit\_margin, dan ROI.

**Out of scope (v1):** Integrasi ERP eksternal, modul penjualan/procurement penuh, mobile app offline, IoT sensor integration.

## 4. Functional Requirements

**FR-01 — Farm Activity**

- Sistem menghitung `duration_hours` otomatis dari `start_time` dan `end_time` (format HH:MM)
- Sistem menghitung `total_labor_cost`, `total_input_cost`, `total_equip_cost`, dan `total_cost` saat validasi
- Fuel cost default Rp 1/liter jika tidak diisi manual (nilai default dapat dikonfigurasi)
- Submit: sistem membuat Input Stock Record (Out) per baris input; validasi stok sebelum submit
- Submit: akumulasi `usage_hours` ke Farm Equipment master
- Cancel: semua Input Stock Record terkait otomatis di-cancel

**FR-02 — Labor Attendance**

- `wage_rate` dan `overtime_rate` (1,5× regular) ditarik otomatis dari Farm Worker master jika belum diisi
- `hours_worked` dihitung dari `check_in`/`check_out`; Half Day default 4 jam
- Status Absent: `total_wage` dan `net_pay` = 0
- `net_pay` = `total_wage` + `transport_allowance` + `meal_allowance`
- Validasi: tidak boleh ada duplikasi attendance untuk worker + tanggal yang sama (status ≠ Cancelled)

**FR-03 — Input Stock**

- Saldo stok divalidasi sebelum deduction; jika kurang, sistem throw error dengan nama item, stok tersedia, dan kebutuhan
- Stock Record dibuat otomatis dengan referensi ke Farm Activity (ref\_doctype, ref\_name)

**FR-04 — Farm Cost Sheet**

- Tombol "Refresh Data" menarik ulang semua komponen biaya dan revenue dari dokumen sumber
- Biaya agregat: `labor_cost` + `input_cost` + `equipment_cost` + `maintenance_cost` + `overhead_cost`
- KPI otomatis: `cost_per_ha`, `cost_per_kg`, `gross_profit`, `profit_margin`, `roi`
- Filter by: `farm`, `farm_plot`, `season`, `crop`

**FR-05 — Crop Yield Analysis Report**

- Report dengan filter: farm, season, crop, from\_date, to\_date
- Kolom: crop, season, farm, plot, area planted, est. yield, actual yield, yield/ha, unit, variance %, total revenue, revenue/ha, harvest count
- Chart axis-mixed: Est. Yield vs Actual Yield (bar) + Revenue dalam juta (line) per crop

**FR-06 — Keamanan Query**

- Semua query SQL menggunakan parameterized binding `%(key)s`; tidak ada f-string atau `.format()` pada `frappe.db.sql`

## 5. Non-Functional Requirements

| Kategori | Requirement |
| --- | --- |
| **Keamanan** | Semua SQL parameterized (tidak ada injeksi); permission Frappe standard per DocType |
| **Performa** | Cost Sheet refresh < 3 detik untuk data 1 musim tanam (\~500 aktivitas) |
| **Konsistensi data** | Submit/cancel terikat docstatus Frappe; rollback otomatis jika salah satu operasi gagal |
| **Auditabilitas** | Setiap transaksi (stock deduction, wage calc) memiliki ref\_doctype + ref\_name ke dokumen asal |
| **Kompatibilitas** | Frappe 15 / ERPNext 15; Python 3.10+; MariaDB 10.6+ |
| **Kode** | Tidak ada `map()` di query time-parse — gunakan list comprehension; tidak ada f-string di SQL |
| **Lokalisasi** | Label menggunakan `frappe._()` untuk dukungan multi-bahasa |

## 6. Data Model & DocTypes

| DocType | Tipe | Deskripsi Singkat |
| --- | --- | --- |
| Farm | Master | Data kebun/farm (nama, luas total, lokasi) |
| Farm Plot | Master | Sub-lahan dalam satu farm |
| Crop | Master | Jenis tanaman |
| Crop Season | Master | Musim tanam (start\_date, end\_date) |
| Farm Worker | Master | Data tenaga kerja (hourly\_rate, worker\_type) |
| Farm Equipment | Master | Alat berat (total\_usage\_hours diakumulasi) |
| Farm Activity | Transaksi | Aktivitas lapangan; child: Activity Worker, Activity Input, Activity Equipment |
| Labor Attendance | Transaksi | Absensi harian; kalkulasi upah + lembur |
| Input Stock Record | Transaksi | Mutasi stok masuk/keluar; dibuat otomatis dari Activity |
| Input Stock Balance | View/Master | Saldo stok per farm + item; divalidasi saat deduction |
| Equipment Maintenance | Transaksi | Biaya servis alat; link ke Farm Activity |
| Harvest Record | Transaksi | Hasil panen (total\_net\_weight, total\_value, yield\_variance) |
| Planting Record | Transaksi | Data tanam (area\_planted, yield\_unit); di-join di report |
| Farm Expense | Transaksi | Overhead non-aktivitas per farm + season |
| Farm Sales Order | Transaksi | Penjualan hasil pertanian per farm + season |
| Farm Cost Sheet | Agregasi | KPI biaya + revenue per farm/plot/season/crop |

**Relasi kunci:**

- Farm Activity → (1:N) Activity Worker, Activity Input, Activity Equipment
- Farm Activity → (1:N) Input Stock Record (via on\_submit)
- Farm Activity → (1:N) Equipment Maintenance
- Harvest Record → (N:1) Planting Record
- Farm Cost Sheet ← agregasi dari: Labor Attendance, Farm Activity, Equipment Maintenance, Farm Expense, Farm Sales Order, Harvest Record

## 7. Security & Compliance

**SQL Injection Prevention** Semua `frappe.db.sql()` menggunakan `%(key)s` placeholder dengan nilai dikirim sebagai dict. Tidak ada f-string atau `.format()` pada query. Kondisi WHERE dinamis dibangun dari daftar nama kolom + placeholder hardcoded — bukan dari input user langsung.

**Input Validation**

- Stok negatif dicegah sebelum submit via `frappe.throw()`
- Duplikasi attendance dicegah via `frappe.db.get_value()` dengan filter docstatus ≠ Cancelled dan name ≠ self
- Kalkulasi numerik menggunakan `float()` cast eksplisit untuk mencegah type error

**Frappe Permission Model** Akses per DocType dikelola melalui Role Permission Manager Frappe standar. Rekomendasi role minimum:

| Role | Akses |
| --- | --- |
| Farm Operator | Read/Write Farm Activity, Labor Attendance |
| Farm Manager | Full access semua transaksi, approve submit/cancel |
| Finance | Read semua, Write Farm Cost Sheet & Farm Expense |
| System Manager | Full access termasuk master data |

**Audit Trail** Setiap dokumen transaksi menyimpan `ref_doctype` + `ref_name` ke dokumen induk. Frappe menyimpan `creation`, `modified`, `owner`, `modified_by` otomatis di semua DocType.

## 8. Roadmap & Milestones

| Fase | Deliverable | Target |
| --- | --- | --- |
| **v1.0 — Core** | Farm Activity, Labor Attendance, Input Stock, Equipment Management | Selesai (kode tersedia) |
| **v1.1 — Reporting** | Farm Cost Sheet, Crop Yield Analysis Report, bug fixes SQL injection & list comprehension | Sprint aktif |
| **v1.2 — UX** | Dashboard ringkas per farm, alert stok minimum, bulk import absensi via CSV | TBD |
| **v2.0 — Intelligence** | Integrasi AI yield prediction, rekomendasi input berbasis historis, integrasi GreenCore Executive Hub | TBD |

**Kriteria selesai v1.1:**

- [ ] Semua warning `frappe-sql-format-injection` resolved (0 finding)
- [ ] Semua warning `frappe-no-functional-code` resolved (0 finding)
- [ ] Farm Cost Sheet `refresh_data` berjalan tanpa error untuk semua kombinasi filter
- [ ] Crop Yield Analysis report tampil dengan chart di semua browser modern
- [ ] Unit test untuk `_build_conditions`, `_calc_all`, `_calc_total_wage`

**Dependensi eksternal:**

- Frappe 15 stable release
- Master data (Farm, Farm Worker, Crop, Crop Season) harus diisi sebelum transaksi dapat dibuat
