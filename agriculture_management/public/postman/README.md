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

## Bentuk path (penting)
Gunakan **path modul lengkap** dengan nama app di depan:

```
{base_url}/api/method/agriculture_management.field_api.api.<module>.<function>
```

Contoh: `.../api/method/agriculture_management.field_api.api.mobile.login_device`

> **Kenapa bukan `field_api.api.*`?** Di Frappe, segmen pertama pada `/api/method/...`
> diperlakukan sebagai **nama app**. `field_api` adalah *module* di dalam app
> `agriculture_management`, jadi `field_api.api.mobile.login_device` dianggap app
> `field_api` dan gagal dengan error *“App field_api is not installed”*.
>
> Sebagai kenyamanan, app ini juga mendaftarkan **alias pendek** `field_api.api.*`
> (mis. `field_api.api.mobile.login_device`) supaya client boleh memakai bentuk singkat.
> Namun bentuk **path lengkap tetap yang direkomendasikan** dan dipakai di koleksi ini.

## Alur data lapangan (lengkap)
| Alur | Endpoint | Doctype |
|---|---|---|
| Geotag tanaman | `...mobile.sync_batch` (`doctype: Plant Geotag`) + `...mobile.upload_photo` | `Plant Geotag` + `Foto Tanaman` |
| Catat panen | `...mobile.sync_batch` (`Harvest Record`) + `...mobile.upload_attachment` | `Harvest Record` + `Harvest Line` |
| Catat biaya | `...mobile.sync_batch` (`Farm Expense`) + `...mobile.upload_attachment` (field `receipt`) | `Farm Expense` |
| Lapor hama/penyakit | `...mobile.sync_batch` (`Pest and Disease Log`) + `...mobile.upload_attachment` (field `foto`) | `Pest and Disease Log` |

(`...` = `agriculture_management.field_api.api`)

`sync_batch` idempoten per `client_uuid` (per doctype). Foto geotag memakai `upload_photo` (hash + child `Foto Tanaman`); lampiran lain memakai `upload_attachment`.

> **Rencana & aktivitas** sekarang berada di dalam **Planting Record** (tab Aktivitas:
> worker, tanggal rencana, status, tanggal realisasi). Tidak ada lagi endpoint
> `Farm Activity` atau `Rencana Kegiatan`.

## Endpoint lain
- **Bundle**: `...mobile.get_bundle` (termasuk daftar aktivitas Planting Record)
- **Update aktivitas**: `...mobile.update_activity` (`planting_record`, `activity`, `status`, `actual_date`, `worker`, `notes`)
- **AG Field Officer**: `...tasks.field_officer_users`
- **Traceability**: `...traceability.get_traceability`, `...traceability.get_label`
- **WebGIS/Device**: `...gis.get_features`, `...gis.get_feature_detail`, `...gis.review_validation`, `...gis.get_devices`, `...gis.get_field_officer_live`, `...field_officer.decide_device`
- **Cuaca/Diagnosa**: `...weather.get_weather`, `...diagnosis.diagnose`

## Catatan penamaan (baru)
Istilah **`surveyor`** sudah diganti menjadi **`field_officer`** di field dan respons API.
Contoh: `Penugasan.field_officer`, `Device.field_officer`, `Titik Track.field_officer`, dan `gis.get_field_officer_live`.

## Perangkat
Login pertama membuat `Device` berstatus **pending**. Setujui lewat request **WebGIS & Device → Decide Device** (`aksi: "setujui"`) atau menu `Device` di Desk.
