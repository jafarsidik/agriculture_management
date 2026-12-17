# Agriculture Management API — Postman

Koleksi Postman untuk tim developer mobile/klien pihak ketiga. **Backend siap; mobile app tidak disertakan.**

## File
- `agriculture.postman_collection.json`
- `agriculture.postman_environment.json`

## Cara pakai
1. Postman → **Import** kedua file.
2. Pilih environment **Agriculture Management (Staging)**, isi:
   - `base_url` = URL site staging (tanpa trailing slash), mis. `https://office.isavi-tu.com`
3. Jalankan **Auth → Login Device**. Salin `token` dari respons ke variabel environment `token`.
4. Semua request memakai `Authorization: Bearer {{token}}`.

> Semua endpoint dipanggil sebagai `POST {base_url}/api/method/<dotted>`.

## Alur data lapangan (lengkap)
| Alur | Endpoint | Doctype |
|---|---|---|
| Geotag tanaman | `field_api.api.mobile.sync_batch` (`doctype: Plant Geotag`) + `upload_photo` | `Plant Geotag` + `Foto Tanaman` |
| Catat kegiatan | `sync_batch` (`Farm Activity`) + `upload_attachment` | `Farm Activity` + Worker/Input/Equipment |
| Catat panen | `sync_batch` (`Harvest Record`) + `upload_attachment` | `Harvest Record` + `Harvest Line` |
| Catat biaya | `sync_batch` (`Farm Expense`) + `upload_attachment` (field `receipt`) | `Farm Expense` |
| Lapor hama/penyakit | `sync_batch` (`Pest and Disease Log`) + `upload_attachment` (field `foto`) | `Pest and Disease Log` |

`sync_batch` idempoten per `client_uuid` (per doctype). Foto geotag memakai `upload_photo` (hash + child `Foto Tanaman`); lampiran lain memakai `upload_attachment`.

## Endpoint lain
- **Bundle**: `mobile.get_bundle`
- **Tugas**: `tasks.list_tasks`, `tasks.complete_task`, `tasks.field_officer_users`
- **Traceability**: `traceability.get_traceability`, `traceability.get_label`
- **WebGIS/Device**: `gis.get_features`, `gis.get_feature_detail`, `gis.review_validation`, `gis.get_devices`, `gis.get_field_officer_live`, `field_officer.decide_device`
- **Cuaca/Diagnosa**: `weather.get_weather`, `diagnosis.diagnose`

## Catatan penamaan (baru)
Istilah **`surveyor`** sudah diganti menjadi **`field_officer`** di field dan respons API.
Contoh: `Penugasan.field_officer`, `Device.field_officer`, `Titik Track.field_officer`, dan `gis.get_field_officer_live`.

## Perangkat
Login pertama membuat `Device` berstatus **pending**. Setujui lewat request **WebGIS & Device → Decide Device** (`aksi: "setujui"`) atau menu `Device` di Desk.
