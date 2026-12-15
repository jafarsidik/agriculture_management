# Integration & Automation Engine

Configurable integration between **Agriculture Management**, **ERPNext**, and **GreenCore**.
All behavior is controlled from **Agriculture Settings → Integration & Automation** and from
**Integration Configuration** records — no code changes to enable/disable a feature.

## Status
- Phase 1 (config architecture + Settings UI + connectors) ✅
- Phase 2 (engine, queue, logs, external references, retry/idempotency) ✅
- Phase 3 (ERPNext procurement example: Farm Purchase Order → Purchase Order / Material Request) ✅
- Phase 4 (GreenCore push adapter — generic; per-rule configuration) ◐
- Phase 5 (Integration Dashboard + docs) ◐

## DocTypes
| DocType | Peran |
|---|---|
| `Integration Configuration` | 1 rule: provider, source/target, trigger, execution mode, mapping, params |
| `Integration Field Mapping` | child: `source_field → target_field`, transform, mandatory, default |
| `Integration Log` | riwayat eksekusi (status, error, correlation_id) |
| `Integration Queue` | antrean async + `idempotency_key` + retry |
| `External Reference Mapping` | relasi source↔target (cegah dobel) |

## Settings (Agriculture Settings)
- **General:** `enable_integrations`, `integration_mode` (Disabled/Manual/Automatic/Hybrid),
  `default_sync_behavior`, logging/retry/timeout/notify.
- **ERPNext:** `enable_erpnext_integration`, `erpnext_site_url`, `erpnext_auth_method` (Local/API Key),
  `erpnext_api_key`/`secret` (Password), `erpnext_default_company`, `erpnext_default_warehouse`,
  `erpnext_connection_status`, `erpnext_last_test` (+ **Test ERPNext** di dashboard).
- **GreenCore:** `enable_greencore_integration`, `greencore_base_url`, `greencore_api_key`,
  `greencore_connection_status`, `greencore_last_test` (+ **Test GreenCore**).

## Cara pakai (contoh: Farm Purchase Order → Purchase Order)
1. **Agriculture Settings → Integration & Automation**: aktifkan `enable_integrations`, set
   `integration_mode` = Automatic (atau Hybrid), isi Default Company/Warehouse ERPNext.
2. **ERPNext Connection**: aktifkan `enable_erpnext_integration`, klik **Test ERPNext**.
3. **Integration Configuration**: buat rule
   - provider `ERPNext`, source `Farm Purchase Order`, target `Purchase Order`
   - `execution_mode` = Manual (tombol) / Automatic (on submit) / Approval Required / Scheduled
   - `parameters` = `{"workflow": "purchase_order"}` (atau `"material_request"`, opsional `"create_po_too": true`)
   - `field_mapping` untuk field header; **baris PO** dipetakan otomatis dari `PO Lines` via
     `Farm Input.erpnext_item`.
4. Isi **`erpnext_item`** pada setiap `Farm Input` yang dipakai (mapping ke `Item` ERPNext).
5. Jalankan: **Integration Dashboard → Sync Now**, atau submit dokumen (bila Automatic).
   Target dibuat **Draft** (kecuali rule `auto_submit` + tanpa approval).

## Handler ERPNext yang didukung
| Source | Target | Parameters |
|---|---|---|
| Farm Purchase Order | Purchase Order / Material Request | `workflow`, `create_po_too` |
| Farm Sales Order | Sales Order | — |
| Farm Sales Order | Sales Invoice | — (mengacu ke Sales Order bila sudah ada) |
| Farm Expense | Journal Entry | `expense_account`, `credit_account`, `cost_center?` |
| Input Stock Record | Stock Entry | `warehouse`, `stock_entry_type?` |
| Farm Equipment | Asset | `item_code`, `location`, `asset_category?` |

Mapping baris: **PO → `Farm Input.erpnext_item`**, **Sales → `Crop.erpnext_item`**.
UOM otomatis fallback (`default_uom`/`Nos`) bila UOM tidak ada. Target dibuat **Draft**;
submit hanya bila `auto_submit` dan tanpa approval. Satu sumber boleh punya **beberapa rule**
(mis. Sales Order lalu Sales Invoice); External Reference dipisah per `integration_configuration`.

## Prinsip
- **Non-blocking**: submit dokumen tidak menunggu API eksternal (`frappe.enqueue`, `after_commit`).
- **Idempoten**: `idempotency_key` (rule+doctype+doc+operation) + `External Reference Mapping`.
  Rule yang sama tidak mengeksekusi dokumen yang sama dua kali.
- **Retry**: gagal → diulang sesuai `max_retry_attempts`/`retry_interval`; habis → `Dead`.
- **Sumber kebenaran**: ERPNext = procurement/stok/akunting/sales; GreenCore = risk/compliance/ESG;
  Agriculture = operasional pertanian.
- **Security**: kredensial di field Password (tidak dikembalikan API); aksi konfigurasi hanya
  System Manager / Master Admin; eksekusi hanya dari server (background job).

## Scheduler
- **hourly**: `integration.engine.process_due_queue` (proses antrean yang jatuh tempo).
- **daily**: `integration.engine.retry_failed`, `integration.engine.run_scheduled_rules`.

## Integration Dashboard
Desk → `/desk/integration-dashboard`: status koneksi, jumlah rule, antrean, sukses/gagal,
external references, error terbaru, dan tombol **Test ERPNext / Test GreenCore / Sync Now /
Retry Failed / Buka Settings / Lihat Log**.

## GreenCore (dua arah + mode Local/Remote)
GreenCore juga Frappe, jadi tidak perlu framework baru.

**Mode koneksi (`greencore_auth_method`):**
- **Local** (default): GreenCore di **site yang sama** → dibuat langsung lewat ORM
  (`frappe.new_doc(target_doctype).insert()`), **tanpa API key/HTTP** (hemat).
- **API Key**: remote, header `X-API-KEY`.
- **Token**: remote, header `Authorization: token key:secret` (Frappe REST).

**Push (Agri → GreenCore):** rule `direction=Push`, `target_doctype` = DocType GreenCore
(mode Local) atau `target_api` = `/api/resource/<DocType>` (remote); payload dari
`Integration Field Mapping`.
**Pull (GreenCore → Agri):** GreenCore admin membuat **Data Source (API)** + **Data Sync Job**
menuju `agriculture_management.agriculture_integration.api.get_source_data` (pakai user integrasi Agri
+ API key/secret), lalu **Field Mapping** milik GreenCore memetakan ke target doctype-nya.

> Jika GreenCore satu site: gunakan **Local** untuk push (tanpa API key), dan untuk pull
> GreenCore tetap bisa memakai Data Source (API) — atau memanggil helper Python langsung.

## Runbook & troubleshooting
- **Test koneksi**: tombol **Test ERPNext / Test GreenCore** di dashboard. Local = cek app/site; Remote = ping.
- **Mapping Items**: tombol **Mapping Items** menampilkan berapa `Farm Input`/`Crop` yang belum punya `erpnext_item`.
  Auto-map (uji dulu) lewat API — hanya mengisi link ke Item yang **sudah ada**, tidak membuat Item baru:
  ```python
  frappe.call("agriculture_management.agriculture_integration.api.auto_map_items", dry_run=1)
  frappe.call("agriculture_management.agriculture_integration.api.auto_map_items", dry_run=0)
  ```
- **Antrean macet**: buka `Integration Queue`, lihat `error_message`; **Retry Failed** mengulang item `Dead`/`Failed`.
- **Tidak ada eksekusi otomatis**: pastikan `enable_integrations`, `integration_mode` = Automatic/Hybrid,
  rule `enabled` + `execution_mode` = Automatic + `trigger_event` cocok.
- **Target tetap Draft**: `auto_submit` mati atau `approval_required` aktif (memang by design).
- **Error akuntansi**: Journal Entry butuh `expense_account`/`credit_account`; Asset butuh `item_code` aset +
  `location`; Stock Entry butuh `warehouse`; Sales butuh `Crop.erpnext_item`.
- **Performa**: `doc_events("*")` memakai cache sumber otomatis (5 menit; invalid saat rule disimpan).
- **Keamanan**: kredensial disimpan sebagai Password (tidak dikembalikan API); aksi test/retry hanya
  System Manager/Master Admin; eksekusi hanya dari server.

## Migrasi & aktifasi
`bench migrate` (membuat DocType + field Settings + rule contoh **disabled**), lalu `bench restart`.
Rule contoh dibuat patch `setup_integration_defaults` (nonaktif) — aktifkan setelah mapping Item siap.