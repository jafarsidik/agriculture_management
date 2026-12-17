# Agronomi & Observasi

DocType inti untuk memantau pertumbuhan tanaman, kondisi tanah, dan kesehatan tanaman.
Semua otomatis mengisi `farm`/`farm_plot`/`crop`/`season` dari **Planting Record** yang ditautkan.

| DocType | Fungsi | Field kunci |
|---|---|---|
| **Crop Observation** | observasi pertumbuhan per planting | planting_record, observation_date, growth_stage, plant_height_cm, leaf_count, condition, photo, lat/lon |
| **Soil Test** | hasil uji/analisis tanah per farm/plot | farm, farm_plot, test_date, sample_id, lab_name, pH, N, P, K, organic_matter, cec, moisture, texture, attachment |
| **Plant Health Assessment** | penilaian kesehatan tanaman | planting_record, assessment_date, health_status, health_score, pest_present, disease_present, symptoms, photo, lat/lon |
| **Crop Nutrient Plan** | rencana pemupukan/nutrisi | planting_record, plan_date, basis, soil_test, status, child **Crop Nutrient Plan Item** |
| **Crop Treatment Plan** | rencana penanganan hama/penyakit | planting_record, plan_date, target, problem, severity, status, child **Crop Treatment Plan Item** |

## Mobile sync (`mobile.sync_batch`)
Registry `sync_batch` kini mendukung (selain Plant Geotag/Farm Activity/Harvest/Pest/Expense):
- `Crop Observation` — payload: `farm`, `planting_record`, `observation_date`, `growth_stage?`, `plant_height_cm?`, `leaf_count?`, `condition?`, `notes?`, `lat?`, `lon?`
- `Soil Test` — payload: `farm`, `farm_plot?`, `planting_record?`, `test_date`, `sample_id?`, `lab_name?`, `ph?`, `nitrogen?`, `phosphorus?`, `potassium?`, `organic_matter?`, `cec?`, `moisture?`, `texture?`, `notes?`
- `Plant Health Assessment` — payload: `farm`, `planting_record`, `assessment_date`, `health_status?`, `health_score?`, `pest_present?`, `disease_present?`, `symptoms?`, `notes?`, `lat?`, `lon?`

Foto: unggah via `mobile.upload_attachment` (setelah metadata sync) dengan `doctype` + `client_uuid`;
target field: `Crop Observation.photo`, `Plant Health Assessment.photo`, `Soil Test.attachment`.

## Catatan
- Idempoten per `client_uuid`.
- Validasi sync: record harus milik farm field_officer; `planting_record` wajib untuk Crop Observation & Plant Health.
- Menu: grup **Agronomi** di sidebar + kartu Workspace Agriculture Management.
- `Soil Nutrient Analysis` direpresentasikan sebagai field nutrisi pada **Soil Test** (hindari duplikasi doctype).
- Penghubung masa depan: WebGIS (titik observasi), GreenCore (environmental observation), dan laporan agronomi.