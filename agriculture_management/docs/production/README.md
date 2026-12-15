# Perencanaan Produksi

DocType untuk merencanakan target panen, memperkirakan hasil, dan menjadwalkan panen.
Semua dapat ditautkan ke **Planting Record**; `farm`/`farm_plot`/`crop`/`season`
otomatis terisi dari planting bila kosong, dan tanggal default ke hari ini bila
tidak diisi (mobile menyusul).

| DocType | Fungsi | Field kunci |
|---|---|---|
| **Production Plan** | rencana produksi per farm/season dengan target per petak | plan_name, farm, season, plan_date, status, child **Production Plan Item** |
| **Yield Forecast** | perkiraan hasil untuk satu planting | planting_record, forecast_date, forecast_qty, unit, method, confidence |
| **Harvest Schedule** | jadwal/ jendela panen | planting_record, planned_date, window_end, estimated_qty, unit, status |
| **Production Variance** (report) | target vs realisasi panen per item rencana | production_plan, farm, farm_plot, crop, target_qty, actual_qty, variance, achievement % |

## Alur kerja

1. Buat **Planting Record** (Season & Planting) lalu catat planting record tersebut
   pada **Yield Forecast** / **Harvest Schedule**; farm, plot, crop, season terisi otomatis.
2. Susun **Production Plan**: satu baris `Production Plan Item` per petak
   (`farm_plot`, `crop`, `target_qty`, `unit`, `target_harvest_date`, opsional `planting_record`).
3. Tandai status rencana: `Draft` → `Approved` → `Completed`.
4. Catat panen nyata lewat **Harvest Record** (Harvest & Sales, dari mobile).
5. Buka report **Production Variance** untuk melihat realisasi vs target per item,
   termasuk **Achievement %** (`actual / target × 100`).

## Cara hitung Production Variance

- Realisasi = `SUM(Harvest Record.total_net_weight)` untuk petak yang sama.
- Bila item punya `crop`, harvest harus crop yang sama; bila punya `planting_record`,
  harvest harus dari planting yang sama.
- Filter tanggal (`from_date`/`to_date`) membatasi harvest pada rentang, tetapi baris
  rencana tetap tampil walau belum ada panen (realisasi 0).
- `variance_qty = actual − target`; `achievement = actual / target × 100` (kosong bila target 0).

## Catatan

- Menu: grup **Produksi** di sidebar + kartu Workspace Agriculture Management
  (Production Plan, Yield Forecast, Harvest Schedule, Production Variance).
- Child table **Production Plan Item** punya controller sendiri (wajib, jika tidak
  `bench migrate` gagal dengan `ImportError`).
- Memakai helper bersama `agriculture_management/agronomy.py`
  (`fill_from_planting`, `ensure_date`) — juga dipakai DocType agronomi.
- Tidak menduplikasi mesin akuntansi/stok: nilai ekonomi tetap di ERPNext;
  modul ini fokus pada target & realisasi produksi.