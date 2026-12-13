# Geotag DAS — Frontend (SPA)

SPA Vue 3 + TypeScript + [frappe-ui](https://github.com/frappe/frappe-ui) +
Tailwind untuk dashboard WebGIS **Geotag DAS** (app Frappe `hse_qita`).

## Prasyarat

- Node.js 20+ (dikembangkan di 24)
- Bench Frappe berjalan (dev server backend `:8000`, socket `:9000`)

## Development

```bash
cd frontend
npm install
npm run dev
```

Dev server Vite berjalan di **`http://localhost:5175`** dan mem-proxy
`/desk|/app|/login|/api|/assets|/files|/private` ke bench Frappe
(`frappe-ui/vite` → `frappeProxy`).

- Dashboard: `http://localhost:5175/geotag-das/`
- Halaman peta publik: `http://localhost:5175/share/<token>`

Base dev adalah `/geotag-das/` agar cocok dengan base router
(`createWebHistory('/geotag-das/')`). Route `/share/*` (di luar base) diarahkan
ke `index.html` oleh middleware dev kecil di `vite.config.ts`.

### Mode mock (tanpa backend)

```bash
VITE_USE_MOCK=1 npm run dev
```

Saat `VITE_USE_MOCK=1`, lapisan API (`src/api/transport.ts`) mengganti
`resourceFetcher` frappe-ui dengan mock server (`src/api/mock/server.ts`) berisi
data contoh realistis (entitas, SK, blok, petak, ribuan titik tanaman). Halaman
tidak tahu apa-apa soal mock — tidak ada `if (mock)` di komponen.

Pilih role yang didemokan (mis. untuk membuktikan Konsultan read-only):

```text
http://localhost:5175/geotag-das/?mock_user=Konsultan
```

Nilai lain: `Admin`, `Surveyor`, `Administrator` (default). Bisa juga mengatur
`localStorage['geotag_das.mock_user']`.

### Backend (DocType nyata)

DocType modul **`Rehab DAS`** (SK, Blok, Petak, Tanaman, Surveyor, Device,
Penugasan, Share WebGIS, Ticketing, Sesi Surveyor, Titik Track, dst.) sudah
tersedia beserta permission dan seed. Untuk menjalankannya tanpa mock, jalankan
`bench --site <site> migrate` lalu buka dev server tanpa `VITE_USE_MOCK`.
Daftar lengkap, matriks permission, dan celah yang diketahui ada di
[`../docs/DOCTYPES.md`](../docs/DOCTYPES.md).

## Halaman tabel (Fase 2)

Alamat di dev (mock): `http://localhost:5175/geotag-das/...`

| Route | Isi |
|---|---|
| `/entitas` | Entitas Perusahaan |
| `/sk-ippkh` | SK IPPKH |
| `/sk-rehab` | SK Rehab DAS (klik baris → detail) |
| `/sk-rehab/:name` | Detail SK bertab: Blok, Petak, Jenis Tanaman, Kegiatan, Tanaman, Waypoint, Dashboard, Map |
| `/surveyor` | Surveyor & Penugasan: tab Surveyor, Device, Penugasan |
| `/laporan` | Laporan & Ekspor: buat job (Shapefile/File GDB/GeoPDF) per SK + periode, pantau progres, unduh |
| `/share` | Share WebGIS: kelola tautan peta publik (judul, layer, kedaluwarsa), salin/cabut |
| `/share/:token` | Peta publik read-only untuk tautan yang masih aktif (tanpa login) |

Setiap tabel memakai `DataTable` (`src/components/DataTable.vue`) yang
mendukung:

- kotak cari (debounce 300 ms, dikirim sebagai `or_filters` `like`),
- dropdown filter (`filters` `=`),
- sort per kolom (server-side),
- pagination server-side,
- ekspor **CSV** sesuai filter + sort aktif (tombol "Ekspor CSV"),
- state loading / kosong / error + "Coba lagi".

Tabel anak di detail SK terfilter parent: Blok/Petak/Kegiatan/Tanaman ke SK
yang dibuka (khusus Tanaman, filter `sk_rehab_das` wajib). Pengecualian: Jenis
Tanaman (master global) dan Waypoint (nasional) sengaja tanpa filter parent —
lihat `../docs/ASSUMPTIONS.md` §6.1. Tabel bantu yang tidak perlu diekspor
memakai `hide-export`.

Aksi tulis hanya muncul untuk role yang boleh menulis (`Master Admin`,
`Admin`, `Surveyor`). Untuk membuktikan form/tombol tersembunyi bagi
Konsultan:

```text
http://localhost:5175/geotag-das/surveyor?mock_user=Konsultan
```

Di halaman detail SK, "Unggah Boundary" membuka dialog (berkas, CRS,
progres impor). Pada Fase 2 mock hanya menerima **nama berkas**; unggah
multipart sebenarnya menunggu backend (lihat `../docs/ASSUMPTIONS.md` §6.4).

### Laporan & ekspor

Halaman `/laporan` membuat *job* `Export Job` lewat `frappe.client.insert`
(berlaku di mock maupun backend nyata), sehingga riwayatnya tersimpan sebagai
DocType. Pilih SK Rehab DAS, periode, dan tipe berkas, lalu tekan **Buat
Ekspor**. Tabel riwayat menampilkan status, progres `n/total`, dan tombol
**Unduh** saat job `Selesai` punya `file_url`.

Di mode mock, job baru maju otomatis `Menunggu → Diproses → Selesai` (≈6 dtk,
polling 1,5 dtk) dan hasil unduhannya berupa berkas `.txt` contoh. Di backend
nyata, endpoint `report.export_status` belum ada, jadi job baru berhenti di
`Menunggu` sampai worker ekspor diimplementasikan — polling berhenti dengan
tenang tanpa error.

### Share WebGIS

`/share` membuat tautan publik (`Share WebGIS` DocType). Isi judul, pilih SK
opsional (bbox awal diambil dari blok SK), tanggal kedaluwarsa opsional, dan
layer yang ditampilkan. Setelah dibuat, URL `/share/<token>` bisa disalin;
tombol **Cabut** menonaktifkan tautan tanpa menghapus riwayat. Hanya
`Master Admin`, `Admin`, dan `System Manager` yang boleh membuat/mencabut
(sesuai permission DocType); role lain melihat daftar saja.

Halaman publik `/share/:token` menampilkan peta MapLibre read-only dengan bbox
dan layer dari tautan; tidak ada popup/edit. Token contoh di mode mock:
`/share/pub-barito-2026` dan `/share/pub-musi-2026` (yang kedua sudah
kedaluwarsa untuk menguji pesan). Di backend nyata, `share.get_public_view`
belum ada sehingga build hybrid memakai fallback mock untuk token contoh.

## Peta (Fase 3a)

Engine peta: **MapLibre GL JS** (`maplibre-gl`, ditambahkan sebagai dependensi;
CSS-nya diimpor di `src/main.ts`). Tidak ada API key; basemap memakai tile OSM
dan Esri World Imagery.

| Route | Isi |
|---|---|
| `/webgis` | Peta penuh: panel **Layer**, **Filter**, **Data** + peta |
| `/sk-rehab/:name` → tab **Map** | Peta yang sudah terfilter ke SK tersebut |

Kontrol di peta:

- **Layer**: checkbox visibilitas + slider opasitas + legenda warna per layer
  (Blok, Petak, Tanaman, Waypoint). Tanpa refetch saat opasitas berubah.
- **Basemap**: OSM / Satelit / Kosong.
- **Ukur**: klik 2 titik → jarak, 3+ titik → luas (dihitung lokal, tanpa turf).
- **Cari SK**: ketik ≥2 karakter (nomor SK / nama DAS) lalu pilih hasil →
  semua layer terfilter dan peta dipusatkan ke extent blok SK.
- **Filter Tanaman**: kondisi dan status validasi.
- **Kursor**: koordinat lng/lat di bawah peta.
- **Reset tampilan**: kembali ke tampilan awal (di detail SK: extent blok SK).
- **Data**: klik fitur → detail agregat (pemilik, luas, jumlah tanaman,
  validasi). Foto mock dirender sebagai placeholder berlabel "contoh".

Perilaku data: layer dimuat per bbox saat peta berhenti bergerak (debounce
250 ms), request lama dibatalkan (`abort`), dan hasil per bbox+zoom+filters
di-cache (LRU 60, TTL 30 detik). Di bawah zoom 12 titik tanaman/waypoint
diklaster oleh server; klik klaster memperbesar peta.

Demo cepat (mock, tanpa backend):

```bash
cd frontend
VITE_USE_MOCK=1 npm run dev
```

1. Buka `http://localhost:5175/geotag-das/webgis` — layer Blok & Tanaman
   langsung tampil.
2. Ganti basemap, toggle layer, geser opasitas.
3. Zoom melewati ambang klaster (12) untuk melihat titik individual.
4. Klik sebuah Blok → panel **Data** menampilkan luas/pemilik/jumlah tanaman.
5. Cari SK (mis. `Barito`) lalu pilih hasilnya → semua layer terfilter.
6. Klik **Ukur**, klik 2–3 titik untuk jarak/luas.
7. Buka `http://localhost:5175/geotag-das/sk-rehab/SK-RKP-2026-001` → tab
   **Map**.

Kontrak endpoint peta & asumsi backend: `../docs/ASSUMPTIONS.md` §7.

## Peta interaktif & aksi tulis (Fase 3b)

- **Marker & klaster**: titik individual saat zoom ≥ 12, klaster berangka di
  bawahnya; label/angka memakai glyph publik demotiles (tanpa aset lokal).
- **Hover**: nama fitur muncul di dekat kursor; klik fitur membuka popup dan
  menyorot marker. Klik peta kosong atau `Escape` menutup popup.
- **Legenda bisa diklik**: klik warna di legenda memfilter `kondisi`/`status`
  layer, tersinkron dengan dropdown Filter; klik ulang menghapus filter.
- **Review Tanaman** (hanya `canReview`): tombol **Setujui**/**Tolak** di popup
  peta dan panel Data; setelah sukses layer dimuat ulang dan status baru
  dipertahankan di popup.
- **Waypoint** (hanya `canWrite`, hanya di `/webgis`): **Tambah waypoint** →
  klik peta → isi form; **Pindahkan** dari popup marker → klik lokasi baru →
  konfirmasi. Setelah simpan, layer Waypoint dinyalakan, cache dibersihkan,
  dan kamera terbang ke titik tersebut.
- **Pratinjau boundary** di detail SK: pilih `.geojson`/`.json` → tab Map
  otomatis terbuka dan menampilkan geometri sebelum diunggah. `.zip/.shp/.kml`
  menampilkan catatan menunggu backend. Geometri pratinjau tidak pernah
  diunggah.

Demo (mock):

```bash
cd frontend
VITE_USE_MOCK=1 npm run dev
```

| URL | Peran | Yang bisa dicoba |
|---|---|---|
| `/geotag-das/webgis?mock_user=Administrator` | tulis + review | klik Tanaman "Perlu Review" → **Setujui**; **Tambah waypoint** → klik peta → simpan; **Pindahkan** marker |
| `/geotag-das/webgis?mock_user=Surveyor` | tulis | tambah/pindah Waypoint, tanpa tombol review |
| `/geotag-das/webgis?mock_user=Konsultan` | read-only | tidak ada tombol tulis/review |
| `/geotag-das/sk-rehab/SK-RKP-2026-001?mock_user=Administrator` | tulis + review | **Unggah Boundary** → pilih `.geojson` → tab Map menampilkan pratinjau sebelum unggah |

## Dashboard (Fase 4)

Dua dashboard read-only, memakai `frappe-ui/charts`:

| Route | Isi |
|---|---|
| `/geotag-das/sk-rehab/SK-RKP-2026-001?tab=dashboard` | Dashboard satu SK: 5 kartu ringkasan, doughnut komposisi kewajiban, kurva S |
| `/geotag-das/dashboard` | Ringkasan lintas SK: 5 kartu agregat, dua chart, tabel progres per SK |

- Tabel per SK diurutkan dari capaian terendah; klik nomor SK membuka tab
  Dashboard SK tersebut.
- `?tab=` adalah deep link saat mount; klik tab tidak menulis ulang URL.
- Dashboard tidak menampilkan aksi tulis/review, termasuk untuk Konsultan.
- Data mock memvariasikan realisasi per SK; `serah_terima` masih `0` sampai
  semantik backend dikonfirmasi (lihat `../docs/ASSUMPTIONS.md` §9).

Demo:

```bash
cd frontend
VITE_USE_MOCK=1 npm run dev
```

Buka `http://localhost:5175/geotag-das/dashboard` dan
`http://localhost:5175/geotag-das/sk-rehab/SK-RKP-2026-001?tab=dashboard`.
Tambahkan `?mock_user=Konsultan` untuk memastikan tidak ada aksi tulis.

## Monitoring surveyor (Fase 5)

Halaman `/geotag-das/monitoring` menampilkan:

- daftar surveyor dengan status online/offline, kecepatan, dan waktu posisi
  terakhir;
- marker surveyor di peta beserta rute perjalanan pada tanggal terpilih;
- ringkasan rute (jarak, durasi, jumlah titik) dan daftar sesi;
- cakupan harian 7 hari terakhir (sesi, jarak, durasi, titik) — aktivitas,
  bukan luas area.

Demo:

```bash
cd frontend
VITE_USE_MOCK=1 npm run dev
```

Buka `http://localhost:5175/geotag-das/monitoring`. Di mode mock posisi
diperbarui setiap 5 detik, sedangkan rute dan sesi deterministik per surveyor +
tanggal. Tambahkan `?mock_user=Konsultan` untuk memastikan halaman tetap
read-only: tidak ada kontrol mulai/akhiri sesi untuk role mana pun.

Realtime memakai socket `geotag_das_surveyor_live` dengan fallback polling
setiap 20 detik. `VITE_SOCKET_URL` mengatur URL socket di client;
`VITE_SOCKET_TARGET` mengatur target proxy `/socket.io` saat dev.

## Build

```bash
npm run build
```

Build memakai plugin resmi `frappe-ui/vite` (`vite.config.ts`):

- Aset SPA → `../hse_qita/public/geotag_das/` (dilayani di
  `/assets/hse_qita/geotag_das/...`); base produksi diturunkan otomatis dari
  `outDir`.
- HTML entry → `../hse_qita/www/geotag-das.html` (oleh `buildConfig`) dan
  `../hse_qita/www/share.html` (oleh plugin kecil `copyIndexHtmlPlugin`).
- `jinjaBootData` menyisipkan blok `{% for key in boot %}` ke HTML produksi;
  controller `www/*.py` yang mengisinya (lihat bawah).

Jalankan `npm run build` sebelum deploy. Direktori aset hasil build
(`hse_qita/public/geotag_das/`) tidak di-commit (lihat `.gitignore` root).

### Serving di Frappe

HTML hasil build dilayani oleh controller `www` (pola dari dokumentasi Frappe):

- `hse_qita/www/geotag-das.py` — `no_cache = 1`; mengalihkan `Guest` ke
  `/login?redirect-to=%2Fgeotag-das`; mengisi
  `context.boot = { csrf_token, user }`.
- `hse_qita/www/share.py` — halaman publik read-only; **tidak** mengalihkan
  guest, tetap mengisi `boot`.

`hooks.py` menambahkan `website_route_rules` untuk `/geotag-das` dan `/share`.

## Test

```bash
npm run test        # atau: npx vitest run
```

Vitest + @vue/test-utils + jsdom.

## Konfigurasi

| Env | Default | Guna |
|---|---|---|
| `VITE_USE_MOCK` | (kosong) | `1` mengaktifkan mock server |
| `VITE_API_MODULE_PREFIX` | `geotag_das.api` | Prefix namespace method API |
| `VITE_SOCKET_URL` | origin halaman | URL socket.io untuk feed live |
| `VITE_SOCKET_TARGET` | `http://127.0.0.1:9000` | Target proxy `/socket.io` saat dev |

Transport:
`VITE_USE_MOCK=1` → mock; selain itu → `frappeRequest` (memberi prefix
`/api/method/` dan header CSRF dari `window.csrf_token`).

## Struktur

```
src/
  api/        # satu file per modul (transport, auth, gis, ...) + mock/
  components/ # layout/, common/, webgis/ (peta + kontrol)
  pages/      # satu folder per halaman
  router/     # vue-router + guard sesi
  stores/     # Pinia (session)
  utils/      # format, dll
```

Kontrak API & asumsi backend: `../docs/ASSUMPTIONS.md`.
