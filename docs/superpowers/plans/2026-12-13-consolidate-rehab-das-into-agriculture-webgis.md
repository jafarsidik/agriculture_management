# Consolidate Rehab DAS into Agriculture Management (WebGIS-first) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fold the `Rehab DAS` module into a single `Agriculture Management` module whose only web screen is a WebGIS map (Farm / Farm Plot / Plant Geotag / Waypoint / Device), kept in lockstep with the mobile surveyor client.

**Architecture:** Backend first: rename/absorb Rehab DAS doctypes into the Agriculture Management module, add geometry to Farm/Farm Plot, add `Perizinan` and `Plant Geotag`, re-point kept links to Farm, then delete the unused doctypes. Rewrite the `geotag_das.api.*` layer/mobile methods against the new model. Trim the Vue SPA to the map and rebrand its route. Update the mobile client payloads in the same release. Finish with Desk dock/sidebar/workspace.

**Tech Stack:** Frappe 15/16, ERPNext 16, MariaDB, Python 3.10+; Vue 3 + TypeScript + MapLibre + frappe-ui (Vitest); Expo React Native (Jest); `bench` CLI.

**Spec:** `apps/agriculture_management/docs/superpowers/specs/2026-12-13-consolidate-rehab-das-into-agriculture-webgis-design.md`

## Global Constraints

- Frappe v16 bench at `/home/jafarsidik/myapps-v16`; app at `apps/agriculture_management`.
- All `frappe.db.sql` uses parameterized `%(key)s` bindings — no f-strings/`.format()`.
- No real data migration: patches change schema only.
- Server and mobile client ship **in the same release** (lockstep); payload renames are allowed to be breaking.
- Mobile auth stays username/password; add first-run server URL + device id.
- Kept doctypes keep their names (`Surveyor`, `Device`, `Waypoint`, `Share WebGIS`, `Export Job`, `Foto Tanaman`).
- Deleted doctypes: `SK IPPKH`, `SK Rehab DAS`, `Blok`, `Petak`, `Jenis Tanaman`, `Kegiatan`, `Rencana Progres`, `Ticketing`.
- Backend test runner: `bench --site dev16.local run-tests --app agriculture_management`; single module: `--module agriculture_management.geotag_das.tests.test_api`.
- Frontend tests: `npm --prefix apps/agriculture_management/frontend run test`. Mobile tests: `npm --prefix /home/jafarsidik/mobile-surveyor/mobile test`.

## Review Focus

- **Malformed/empty `boundary` JSON** on Farm/Farm Plot → `get_features` must skip the row, not 500.
- **Duplicate `client_uuid`** re-sync → server answers `duplicate`, never inserts a second `Plant Geotag`.
- **Plant point outside its Farm Plot** → `sync_batch` returns `rejected` with a Bahasa reason; never inserted.
- **Resumed photo upload** interrupted mid-chunk → continues from last ack; final `sha256` match required.
- **Read-only role (Konsultan)** → no write/review affordances in the SPA *and* server permission still blocks writes.
- **Dangling links** after deletion (`Penugasan`, `Export Job`) → migration re-points to Farm before old doctypes drop.
- **Device on map** with no session yet → returns empty list, not an error.

---

## Phase A — Backend model consolidation

### Task 1: Add geometry + permit link to Farm

**Files:**
- Modify: `agriculture_management/agriculture_management/doctype/farm/farm.json`
- Test: `agriculture_management/agriculture_management/doctype/farm/test_farm.py`

**Interfaces:**
- Produces: `Farm` fields `boundary` (Code, GeoJSON), `bbox` (Small Text), `perizinan` (Link → Perizinan).

- [ ] **Step 1: Write the failing test**

```python
def test_farm_has_geometry_and_permit_fields():
    meta = frappe.get_meta("Farm")
    assert meta.has_field("boundary")
    assert meta.has_field("bbox")
    assert meta.get_field("perizinan").options == "Perizinan"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `bench --site dev16.local run-tests --module agriculture_management.agriculture_management.doctype.farm.test_farm`
Expected: FAIL (field missing).

- [ ] **Step 3: Add the three fields to `farm.json`**

Append to `field_order` and `fields`: a Section Break, `boundary` (`fieldtype: Code`, `options: JSON`), `bbox` (`Small Text`), `perizinan` (`Link`, `options: Perizinan`). Then `bench --site dev16.local migrate`.

- [ ] **Step 4: Run test to verify it passes**

Run: same as Step 2. Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add agriculture_management/agriculture_management/doctype/farm
git commit -m "feat(farm): add boundary, bbox, perizinan fields"
```

### Task 2: Add geometry to Farm Plot

**Files:**
- Modify: `agriculture_management/agriculture_management/doctype/farm_plot/farm_plot.json`
- Test: `agriculture_management/agriculture_management/doctype/farm_plot/test_farm_plot.py`

**Interfaces:**
- Produces: `Farm Plot` fields `boundary` (Code/JSON), `bbox` (Small Text).

- [ ] **Step 1: Write the failing test** — `assert frappe.get_meta("Farm Plot").has_field("boundary")` and `has_field("bbox")`.
- [ ] **Step 2: Run to fail** — `bench --site dev16.local run-tests --module agriculture_management.agriculture_management.doctype.farm_plot.test_farm_plot`.
- [ ] **Step 3: Add fields to `farm_plot.json`, then `bench --site dev16.local migrate`.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(farm-plot): add boundary, bbox fields"`.

### Task 3: Add `kategori` to Crop

**Files:**
- Modify: `agriculture_management/agriculture_management/doctype/crop/crop.json`
- Test: `agriculture_management/agriculture_management/doctype/crop/test_crop.py`

**Interfaces:**
- Produces: `Crop.kategori` Select(`Kayu Keras\nKayu Cepat Tumbuh\nMPTS`).

- [ ] **Step 1: Write the failing test** — create a Crop with `kategori="Kayu Keras"`, assert it saves; assert meta has `kategori`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Add `kategori` field to `crop.json`, migrate.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(crop): add kategori to absorb Jenis Tanaman"`.

### Task 3B: Crop Season progress target fields (absorbs Kegiatan/Rencana Progres)

**Files:**
- Modify: `agriculture_management/agriculture_management/doctype/crop_season/crop_season.json`
- Test: `agriculture_management/agriculture_management/doctype/crop_season/test_crop_season.py`

**Interfaces:**
- Produces: `Crop Season` fields `target_plants` (Int), `realized_plants` (Int), `progress_percent` (Percent) — replaces the deleted `Kegiatan`/`Rencana Progres`.

- [ ] **Step 1: Write the failing test** — `assert frappe.get_meta("Crop Season").has_field("target_plants")` and `has_field("progress_percent")`.
- [ ] **Step 2: Run to fail** — `bench --site dev16.local run-tests --module agriculture_management.agriculture_management.doctype.crop_season.test_crop_season`.
- [ ] **Step 3: Add the three fields to `crop_season.json`, then `bench --site dev16.local migrate`.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(crop-season): progress target fields"`.

### Task 4: Create `Perizinan` doctype

**Files:**
- Create: `agriculture_management/agriculture_management/doctype/perizinan/{__init__.py,perizinan.json,perizinan.py}`
- Test: `agriculture_management/agriculture_management/doctype/perizinan/test_perizinan.py`

**Interfaces:**
- Produces: `Perizinan` fields `nomor_sk` (Data, reqd, unique via autoname), `tanggal_sk` (Date), `jenis` (Select: `IPPKH\nPersetujuan Penggunaan Kawasan Hutan\nLainnya`), `entitas` (Data), `luas_ha` (Float), `file_sk` (Attach), `keterangan` (Small Text). `autoname: field:nomor_sk`.

- [ ] **Step 1: Write the failing test**

```python
def test_create_perizinan_ipkkh():
    doc = frappe.get_doc({"doctype": "Perizinan", "nomor_sk": "IPPKH-001",
        "jenis": "IPPKH", "entitas": "PT Contoh"}).insert()
    assert doc.name == "IPPKH-001"
    assert frappe.get_meta("Perizinan").get_field("jenis").options
    doc.delete()
```

- [ ] **Step 2: Run to fail** — module does not exist.
- [ ] **Step 3: Create `perizinan.json` (module `Agriculture Management`) and empty `perizinan.py` (`class Perizinan(Document): pass`). Migrate.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat: add Perizinan doctype"`.

### Task 5: Create `Plant Geotag` (+ unique `client_uuid`)

**Files:**
- Create: `agriculture_management/agriculture_management/doctype/plant_geotag/{__init__.py,plant_geotag.json,plant_geotag.py}`
- Modify: `agriculture_management/agriculture_management/doctype/foto_tanaman/foto_tanaman.json` (logical home moves to Agriculture Management module)
- Test: `agriculture_management/agriculture_management/doctype/plant_geotag/test_plant_geotag.py`

**Interfaces:**
- Produces: `Plant Geotag` fields `kode` (Data, autoname `field:kode`), `farm_plot` (Link, reqd), `crop` (Link), `kondisi` (Select: `Baik\nTumbuh\nSedang\nMati`), `status_validasi` (Select: `Perlu Review\nDisetujui\nDitolak`, default `Perlu Review`), `latitude` (Float), `longitude` (Float), `waktu_tanam` (Datetime), `device` (Link → Device), `client_uuid` (Data, `unique: 1`), `foto` (Table → Foto Tanaman).
- Produces: `Foto Tanaman.sha256` (Data).

- [ ] **Step 1: Write the failing tests**

```python
def test_unique_client_uuid():
    make_plant(client_uuid="abc")           # helper inserts a valid Plant Geotag
    with pytest.raises(frappe.UniqueValidationError):
        make_plant(client_uuid="abc")

def test_foto_tanaman_has_sha256():
    assert frappe.get_meta("Foto Tanaman").has_field("sha256")
```

- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Create the doctype JSON + controller; add `sha256` to `foto_tanaman.json`; migrate.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat: add Plant Geotag doctype with unique client_uuid"`.

### Task 6: Re-point `Device`, `Penugasan`, `Export Job`

**Files:**
- Modify: `agriculture_management/.../doctype/device/device.json` (add `reason` Small Text)
- Modify: `.../penugasan/penugasan.json` — replace `sk_rehab_das` (Link SK Rehab DAS, reqd) with `farm` (Link Farm, reqd)
- Modify: `.../export_job/export_job.json` — replace `sk_rehab_das` (Link SK Rehab DAS, reqd) with `farm` (Link Farm)
- Test: `.../device/test_device.py`, `.../penugasan/test_penugasan.py`, `.../export_job/test_export_job.py`

**Interfaces:**
- Produces: `Device.reason`; `Penugasan.farm`; `Export Job.farm`.

- [ ] **Step 1: Write failing tests** — `assert frappe.get_meta("Device").has_field("reason")`; `assert "sk_rehab_das" not in [f.fieldname for f in frappe.get_meta("Penugasan").fields]` and `has_field("farm")`; same for `Export Job`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Edit the three JSON files; update any controller references to `sk_rehab_das`; migrate.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "refactor: re-point device/penugasan/export to Farm"`.

### Task 7: Move kept doctypes into the Agriculture Management module

**Files:**
- Move: `agriculture_management/rehab_das/doctype/{device,export_job,foto_tanaman,penugasan,sesi_surveyor,share_webgis,surveyor,titik_track,waypoint}` → `agriculture_management/agriculture_management/doctype/`
- Modify: `agriculture_management/agriculture_management/modules.txt` (remove `Rehab DAS`)
- Modify: each moved `*.json` `module` → `Agriculture Management`
- Test: `agriculture_management/agriculture_management/doctype/waypoint/test_waypoint.py`

**Interfaces:**
- Produces: all kept doctypes have `module == "Agriculture Management"`.

- [ ] **Step 1: Write the failing test**

```python
@pytest.mark.parametrize("dt", ["Waypoint","Device","Surveyor","Penugasan",
    "Sesi Surveyor","Titik Track","Share WebGIS","Export Job","Foto Tanaman"])
def test_kept_doctypes_live_in_agriculture_module(dt):
    assert frappe.db.get_value("DocType", dt, "module") == "Agriculture Management"
```

- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Move the directories; set each JSON `"module": "Agriculture Management"`; remove `Rehab DAS` from `modules.txt`; for each *deleted* doctype still referenced, delete its folder (done in Task 8); run `bench --site dev16.local migrate`.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "refactor: move Rehab doctypes into Agriculture Management module"`.

### Task 8: Delete unused doctypes

**Files:**
- Delete dirs: `rehab_das/doctype/{sk_ippkh,sk_rehab_das,blok,petak,jenis_tanaman,kegiatan,rencana_progres,ticketing}`
- Delete: `rehab_das/` module dir, `rehab_das/workspace/rehab_das/`, `rehab_das/docs/`
- Test: `agriculture_management/geotag_das/tests/test_consolidation.py`

**Interfaces:**
- Consumes: Task 7 moved the kept doctypes out.

- [ ] **Step 1: Write the failing test**

```python
@pytest.mark.parametrize("dt", ["SK IPPKH","SK Rehab DAS","Blok","Petak",
    "Jenis Tanaman","Kegiatan","Rencana Progres","Ticketing"])
def test_removed_doctypes_gone(dt):
    assert not frappe.db.exists("DocType", dt)
```

- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Delete the doctype dirs (including `rencana_progres`) and the `rehab_das` module; `bench --site dev16.local migrate`.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "refactor: delete unused Rehab DAS doctypes"`.

---

## Phase B — API against the new model

### Task 9: Rewrite `gis.py` layer catalog

**Files:**
- Modify: `agriculture_management/geotag_das/api/gis.py` (`LAYER_FIELDS`, `get_features`)
- Test: `agriculture_management/geotag_das/tests/test_api.py`

**Interfaces:**
- Produces: layers `farm`, `farm_plot`, `plant_geotag`, `waypoint`, `device`; `LAYER_FIELDS[layer] = (doctype, pointfields_or_boundary, geometry)`.
- Produces: `get_features(layer="plant_geotag", bbox=None, zoom=12, filters=None, limit=None)`.

- [ ] **Step 1: Write failing tests** — `get_features(layer="farm_plot")` returns a FeatureCollection from polygon `boundary`; `get_features(layer="plant_geotag")` returns points with `kondisi`/`status_validasi`. Add `test_malformed_boundary_is_skipped`: a Farm Plot with `boundary="{"` is excluded, request still 200.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Replace `LAYER_FIELDS` with the 5 new entries; parse `boundary`/`bbox` with a try/except that skips bad JSON.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(gis): layer catalog for agriculture model"`.

### Task 10: `get_feature_detail` for new doctypes

**Files:**
- Modify: `agriculture_management/geotag_das/api/gis.py`
- Test: `agriculture_management/geotag_das/tests/test_api.py`

**Interfaces:**
- Produces: detail for `Farm`/`Farm Plot` (area, `plant_count` = count of `Plant Geotag` in it, validation summary), `Plant Geotag` (crop, kondisi, photos), `Waypoint`, `Device`.

- [ ] **Step 1: Write failing tests** — `get_feature_detail("Farm Plot", name)` includes `plant_count`; `get_feature_detail("Plant Geotag", name)` includes `foto` list.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Update the doctype branches (`Blok`/`Petak`/`Tanaman`/`SK Rehab DAS` → `Farm`/`Farm Plot`/`Plant Geotag`).**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(gis): feature detail for agriculture doctypes"`.

### Task 11: `review_validation` for Plant Geotag

**Files:**
- Modify: `agriculture_management/geotag_das/api/gis.py`
- Test: `agriculture_management/geotag_das/tests/test_api.py`

**Interfaces:**
- Produces: `review_validation(doctype="Plant Geotag", name, keputusan, catatan="")` sets `status_validasi`; throws for other doctypes.

- [ ] **Step 1: Write failing tests** — approve sets `Disetujui`; a user without write permission is rejected.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Change the doctype guard and doc handling from `Tanaman` to `Plant Geotag`.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(gis): review validation for Plant Geotag"`.

### Task 12: Device layer position from last track

**Files:**
- Modify: `agriculture_management/geotag_das/api/gis.py` (`get_surveyor_live` + new `get_devices`)
- Test: `agriculture_management/geotag_das/tests/test_api.py`

**Interfaces:**
- Produces: `get_devices()` → list `{device_id, surveyor, status, latitude, longitude, last_seen}`, position from the surveyor's latest `Titik Track`; empty list when none.

- [ ] **Step 1: Write failing tests** — device with a track returns last lat/lon; device without tracks returns `latitude: None` and does not error.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Implement `get_devices` reusing the `Titik Track` lookup.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(gis): device layer from last track"`.

### Task 13: `mobile.get_bundle` → farms/plots/crops

**Files:**
- Modify: `agriculture_management/geotag_das/api/mobile.py`, `agriculture_management/geotag_das/api/_mobile.py`
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Produces: bundle `{assignment: {farm, perizinan, province, kabupaten, logo_url}, plots: [{id, name, boundary, crop_id}], crops: [{id, name, max_distance_m}], existing_plants: [...], validation_settings, server_time, bundle_version}`.

- [ ] **Step 1: Write failing test** — for an approved device with an active `Penugasan.farm`, `get_bundle()` returns that farm's `Farm Plot`s and `Crop`s.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Rewrite `get_bundle` scoping by `Penugasan.farm`; replace `blocks/petaks/plant_types` with `plots/crops`; replace `_bundle_boundary`/`_bundle_version` inputs.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(mobile): bundle from farms/plots/crops"`.

### Task 14: `mobile.sync_batch` payload + validation

**Files:**
- Modify: `agriculture_management/geotag_das/api/mobile.py` (`_validate_payload`, `_create_plant`, `_blok_names_for_sk` → `_plot_ids_for_farm`)
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Produces: payload keys `farm_plot_id`, `crop_id`; doctype string stays `"Plant Geotag"`. Results statuses `accepted|duplicate|rejected` with reasons `duplicate_client_uuid`, `outside_plot`, `plant_type_not_in_plot`, `device_not_approved`.

- [ ] **Step 1: Write failing tests** — valid point → `accepted` and one `Plant Geotag`; same `client_uuid` again → `duplicate`, still one row; point outside the plot → `rejected` `outside_plot`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Rename keys and re-point validation to `Farm Plot`/`Crop`; insert `Plant Geotag`.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(mobile): sync Plant Geotag against Farm Plot/Crop"`.

### Task 15: `mobile.upload_photo` attaches to Plant Geotag

**Files:**
- Modify: `agriculture_management/geotag_das/api/mobile.py` (`_finalize_photo`, `_store_chunk`)
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Consumes: Task 5 unique `client_uuid`.
- Produces: `_finalize_photo` attaches the assembled image to the `Plant Geotag` with matching `client_uuid`; `sha256` mismatch → `rejected` `sha256_mismatch`.

- [ ] **Step 1: Write failing tests** — full chunk set produces a `Foto Tanaman` child with matching `sha256`; a corrupted stream → `rejected`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Change `attached_to_doctype` from `Tanaman` to `Plant Geotag`.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(mobile): attach photos to Plant Geotag"`.

### Task 16: `share.py` / `report.py` against Farm

**Files:**
- Modify: `agriculture_management/geotag_das/api/share.py`, `agriculture_management/geotag_das/api/report.py`
- Test: `agriculture_management/geotag_das/tests/test_api.py`

**Interfaces:**
- Produces: `share.get_public_view` / `get_public_features` using the new layers; `report.export_status` keyed by `Export Job.farm`.

- [ ] **Step 1: Write failing tests** — public view for a token returns the configured layers from the new catalog; `Export Job` filter uses `farm`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Update both modules to the new doctype names.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(api): share/report on agriculture model"`.

---

## Phase C — WebGIS frontend (webgis-only)

### Task 17: Rebrand route + remove non-map pages

**Files:**
- Modify: `frontend/src/router/index.ts` (`APP_BASE` → `/agriculture-management/`)
- Delete: `frontend/src/pages/{dashboard,entities,sk-ippkh,sk-rehab,surveyor,reports,share,ticketing}/`
- Modify: `frontend/vite.config.ts` (outDir/base), `agriculture_management/www/geotag-das.{html,py}` → `agriculture-management.{html,py}`, `hooks.py` route rules
- Test: `frontend/src/router/index.test.ts`

**Interfaces:**
- Produces: routes `login`, `share-public`, `webgis` only (plus `root` redirect to `webgis`).

- [ ] **Step 1: Write the failing test** — router names dedupe to `['login','share-public','webgis']`; root redirects to `webgis`.
- [ ] **Step 2: Run to fail** — `npm --prefix apps/agriculture_management/frontend run test`.
- [ ] **Step 3: Trim routes, update `APP_BASE`, rename the `www` entry + hook route rules, delete page dirs.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "refactor(webgis): route rebrand and page removal"`.

### Task 18: Map layer catalog for the new doctypes

**Files:**
- Modify: `frontend/src/components/webgis/layers.ts`, `frontend/src/api/gis.ts` (`MapLayerId`)
- Test: `frontend/src/components/webgis/layers.test.ts`

**Interfaces:**
- Produces: `MapLayerId = 'farm' | 'farm_plot' | 'plant_geotag' | 'waypoint' | 'device'`; colors: `farm`/`farm_plot` constant, `plant_geotag` by `kondisi`, `device` constant.

- [ ] **Step 1: Write the failing test** — `LAYERS.map(l => l.id)` equals the five ids; `layerDef('plant_geotag').colorField === 'kondisi'`; parent filter uses `farm`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Replace `blok/petak/tanaman` definitions; update `MapLayerId` and `gis.ts` types.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "refactor(webgis): layer catalog for agriculture layers"`.

### Task 19: Search + filter by Farm/Plot

**Files:**
- Modify: `frontend/src/api/sk.ts` → `frontend/src/api/farm.ts` (rename; search Farm/Plot, extent from `bbox`)
- Modify: `frontend/src/pages/webgis/WebgisPage.vue`
- Test: `frontend/src/api/farm.test.ts`

**Interfaces:**
- Produces: `searchFarm(query)`, `farmExtent(name)`, `distinctValues` for `kondisi`/`status_validasi`.

- [ ] **Step 1: Write the failing test** — `searchFarm('Kebun')` maps rows to `{name, label}`; `farmExtent` reads `bbox`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Implement; update WebgisPage imports and the "Cari" control.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(webgis): search and filter by farm/plot"`.

### Task 20: Webgis-only shell (sidebar/topbar)

**Files:**
- Modify: `frontend/src/components/layout/{Sidebar.vue,Topbar.vue,AppShell.vue}`, `frontend/src/api/roles.ts`
- Test: `frontend/src/components/layout/Sidebar.test.ts`, `frontend/src/api/roles.test.ts`

**Interfaces:**
- Produces: menu is empty or single `WebGIS`; `can(roles,'canWrite'|'canReview')` unchanged (still gates map actions).

- [ ] **Step 1: Write failing tests** — sidebar renders no SK IPPKH/Dashboard links; `menuForRoles(['Konsultan'])` exposes no write/review caps.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Reduce menu to WebGIS; put Export and Device panels in the topbar.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "refactor(webgis): map-only shell"`.

### Task 21: Feature panel / review for Plant Geotag

**Files:**
- Modify: `frontend/src/components/webgis/{FeaturePanel.vue,ReviewDialog.vue,MapPopup.vue}`
- Test: `frontend/src/components/webgis/FeaturePanel.test.ts`

**Interfaces:**
- Consumes: `get_feature_detail("Plant Geotag", name)` (Task 10), `review_validation` (Task 11).

- [ ] **Step 1: Write the failing test** — panel shows `crop`, `kondisi`, photo list; `canReview` shows Setujui/Tolak; read-only hides them.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Update labels/fields and the review call.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(webgis): plant geotag detail and review"`.

### Task 22: Device layer on the map

**Files:**
- Modify: `frontend/src/components/webgis/{layers.ts,useMapData.ts}`, `frontend/src/api/monitoring.ts`
- Test: `frontend/src/components/webgis/useMapData.test.ts`

**Interfaces:**
- Consumes: `get_devices()` (Task 12).

- [ ] **Step 1: Write the failing test** — enabling `device` fetches `get_devices` and renders markers with no tracks as skipped.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Wire the device layer through `useMapData`.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(webgis): device layer"`.

---

## Phase D — Mobile client (lockstep)

### Task 23: First-run server URL screen

**Files:**
- Create: `mobile/src/screens/SetupScreen.tsx`
- Modify: `mobile/src/navigation/RootNavigator.tsx`, `mobile/src/store/settings.ts`, `mobile/src/api/client.ts`
- Test: `mobile/src/store/__tests__/settings.test.ts`

**Interfaces:**
- Produces: `settings.baseUrl` persisted in secure store; `client.ts` reads it instead of `EXPO_PUBLIC_API_BASE_URL`; navigator shows `Setup` before `Login` when empty.

- [ ] **Step 1: Write the failing test** — with no stored URL the initial route is `Setup`; after `setBaseUrl('https://x')` the base URL is used by the client.
- [ ] **Step 2: Run to fail** — `npm --prefix /home/jafarsidik/mobile-surveyor/mobile test`.
- [ ] **Step 3: Implement Setup screen, settings persistence, client read.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(mobile): server URL at first run"`.

### Task 24: Bundle types → farms/plots/crops

**Files:**
- Modify: `mobile/src/api/types.ts`, `mobile/src/api/__tests__/*`
- Test: `mobile/src/api/__tests__/bundle.test.ts`

**Interfaces:**
- Consumes: Task 13 bundle shape.
- Produces: `Bundle` type with `plots`/`crops`; existing test fixtures updated.

- [ ] **Step 1: Write the failing test** — a bundle fixture with `plots`/`crops` parses; legacy `blocks`/`petaks` keys are absent from the type tests.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Update types and fixtures.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "refactor(mobile): bundle plots/crops"`.

### Task 25: Sync payload → `farm_plot_id`/`crop_id`

**Files:**
- Modify: `mobile/src/sync/*`, `mobile/src/db/schema.ts`
- Test: `mobile/src/sync/__tests__/*`

**Interfaces:**
- Consumes: Task 14 payload.

- [ ] **Step 1: Write the failing test** — an outbox item serializes `farm_plot_id`/`crop_id` and `doctype: "Plant Geotag"`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Rename DB columns and serializer keys.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "refactor(mobile): sync payload farm plot/crop"`.

### Task 26: Device registration shows on map

**Files:**
- Modify: `mobile/src/api/*` (device register call), `mobile/src/screens/DashboardScreen.tsx`
- Test: `mobile/src/screens/__tests__/DashboardScreen.test.tsx`

**Interfaces:**
- Consumes: existing `auth.login_device` (kept) + `Device` (Task 6).

- [ ] **Step 1: Write the failing test** — after an approved login the device id is persisted and the dashboard shows it (so the server device layer can match it).
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Persist device id and surface it.**
- [ ] **Step 4: Run to pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(mobile): device id surfacing"`.

---

## Phase E — Desk chrome

### Task 27: Dock

**Files:**
- Modify: `agriculture_management/dock/agriculture_management/agriculture_management.json`
- Test: manual `bench --site dev16.local migrate` + desk check

- [ ] **Step 1: Edit the dock** — remove the `Rehab DAS` item; keep `Web GIS` (URL `/agriculture-management/webgis`) and `Agriculture Management`.
- [ ] **Step 2: `bench --site dev16.local migrate`.**
- [ ] **Step 3: Verify in Desk** the dock shows exactly two items, no `Rehab DAS`.
- [ ] **Step 4: Commit** — `git commit -m "chore(desk): dock without Rehab DAS"`.

### Task 28: Sidebar

**Files:**
- Modify: `agriculture_management/agriculture_management/sidebar/agriculture_management/agriculture_management.json`

- [ ] **Step 1: Edit the sidebar** — sections `Peta & Wilayah` (Farm, Farm Plot, Plant Geotag, Waypoint), `Lapangan` (Surveyor, Device, Penugasan, Sesi Surveyor), `WebGIS` (Share WebGIS, Export Job), `Perizinan`, plus existing `Transaksi`/`Master Data`/`Setup`; drop SK IPPKH/SK Rehab/Blok/Petak/Jenis Tanaman/Kegiatan/Ticketing.
- [ ] **Step 2: `bench --site dev16.local migrate`; verify in Desk.**
- [ ] **Step 3: Commit** — `git commit -m "chore(desk): sidebar for consolidated module"`.

### Task 29: Merge workspaces

**Files:**
- Modify: `agriculture_management/agriculture_management/workspace/agriculture_management/agriculture_management.json`
- Delete: `rehab_das/workspace/rehab_das/` (removed with module in Task 8)

- [ ] **Step 1: Add the Rehab workspace cards (Wilayah & Pemetaan, Field Operations, GIS & Geotagging, WebGIS & Services) as links in the Agriculture Management workspace; keep dashboard cards minimal.**
- [ ] **Step 2: `bench --site dev16.local migrate`; verify one workspace remains.**
- [ ] **Step 3: Commit** — `git commit -m "chore(desk): merge workspaces"`.

### Task 30: Hooks + apps screen

**Files:**
- Modify: `agriculture_management/agriculture_management/hooks.py`

- [ ] **Step 1: Update `website_route_rules`** to `/agriculture-management/...`; update `add_to_apps_screen` route if needed; keep `override_whitelisted_methods` namespace `geotag_das.api.*` mapping to `agriculture_management.geotag_das.api.*`.
- [ ] **Step 2: `bench --site dev16.local migrate`; smoke-test the SPA at the new route.**
- [ ] **Step 3: Commit** — `git commit -m "chore: hooks and route rules for rebrand"`.

### Task 31: Final schema-only consolidation patch

**Files:**
- Create: `agriculture_management/patches/v1_0/consolidate_rehab_into_agriculture.py`
- Modify: `agriculture_management/patches.txt`

- [ ] **Step 1: Write the failing test** — after `bench migrate` on a fresh DB, the removed doctypes do not exist and `modules.txt` has no `Rehab DAS`.
- [ ] **Step 2: Run to fail.**
- [ ] **Step 3: Implement the patch** (idempotent guards: drop removed doctypes if present, re-point `Penugasan`/`Export Job` if needed) and register it in `patches.txt`.**
- [ ] **Step 4: Run to pass** — `bench --site dev16.local migrate`.
- [ ] **Step 5: Commit** — `git commit -m "feat: consolidation migration patch"`.
