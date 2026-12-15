# PDCA-Oriented Sidebar Redesign — Design

- **Date:** 2026-12-15
- **Status:** Proposed (awaiting approval)
- **App:** `agriculture_management`
- **Scope:** Desk navigation (Sidebar + Workspace + Reporting menu), removal of Sesi Surveyor and its dependents, docs page

## 1. Intent

Reorganize the Agriculture Management sidebar so its order follows the work lifecycle
(Plan → Do → Check → Act) **without putting PDCA labels in the sidebar**. Frappe's
Sidebar is two levels only (Section Break → Link), so PDCA is explained in the
documentation page instead of being encoded as a third navigation level.

Alongside the reorder, the user has asked to:

- put **Mapping & Area** as the first section after Home;
- remove **Sesi Surveyor** and its directly dependent features;
- group **Surveyor** and **Penugasan** together (menu only);
- keep **Production Planning** and **Field Activity** separate (plan vs execution);
- keep **Input Stock** and **Post-Harvest** as separate sections;
- merge **Setup** into **Master Data**, keeping **Settings** separate;
- remove the duplicate `Farm` / `Farm Plot` entries from Master Data;
- use English display labels while keeping DocType names unchanged.

## 2. Goals

- A 14-section, two-level sidebar with English labels, an icon on every section, and
  `indent = 1` on every section/link (matching the existing convention).
- No `PLAN` / `DO` / `CHECK` / `ACT` labels in the sidebar.
- No duplicate links and no dead links after Sesi Surveyor removal.
- Sesi Surveyor and its direct dependents removed cleanly from backend, frontend,
  reporting menus, demo seeders, hooks, tests, and docs.
- The live surveyor map (`get_surveyor_live`, `get_devices`) keeps working.
- Workspace cards mirror the new sidebar sections; the Reporting module no longer
  points at the removed report.
- PDCA mapping documented in the `agriculture_docs` Desk page.
- Frontend test suite stays green; Python compiles; a migrate patch handles cleanup.

## 3. Non-goals

- Do **not** rename DocTypes (`Penugasan`, `Penyuluh`, `Kelompok Tani`,
  `Rencana Kegiatan`, `Perizinan`, `Cuaca & Advisory` keep their names).
- Do **not** merge Surveyor and Penugasan into one DocType.
- Do **not** merge Input Stock and Post-Harvest into one section.
- Do **not** add PDCA phase headers or nesting to the sidebar.
- Do **not** change mobile app behavior (it has no Sesi Surveyor dependency).
- Do **not** rewrite historical documents under `.superpowers/` or older design docs.

## 4. Anti-goals (failure looks like)

- A three-level sidebar or PDCA labels leaking into navigation.
- Duplicate navigation entries, or links pointing at a removed DocType/report.
- Breaking live surveyor/device positions while removing route/session history.
- Leaving `Sesi Surveyor` references in hooks, tests, seeds, or docs.

## 5. Constraints

- Frappe Sidebar supports only Section Break → Link; `indent` is visual only.
- Standard JSON is re-imported on `bench migrate`; bump `modified` in edited
  Sidebar/Workspace files.
- Removing a DocType is destructive: `bench migrate` drops its table. A backup is
  required before applying.
- The frontend is Vue 3 + frappe-ui; tests run under Vitest.
- Built assets under `public/` are generated; source changes need a frontend rebuild.

## 6. Current state (what the code shows)

- The sidebar has 15 sections with mixed Indonesian/English labels. `Farm` and
  `Farm Plot` appear twice (Mapping & Area and Master Data).
- `Sesi Surveyor` powers `gis.get_surveyor_route` / `gis.get_surveyor_sessions`,
  the `Surveyor Productivity` report, and `Titik Track.sesi`. The mobile app has no
  Sesi Surveyor writer; only a mock `push_tracks` exists.
- `Surveyor` is the person/master; `Penugasan` is an assignment to a farm/period and
  is used by mobile `current_assignment`. One surveyor has many assignments.
- `Production Plan` / `Yield Forecast` / `Harvest Schedule` are plans; `Farm Activity`
  is execution (workers, inputs, equipment, cost).
- `Input Stock Record` / `Input Stock Balance` are input inventory (purchased and
  consumed by `Farm Activity`); `Post Harvest Batch` / `Packaging` / `Storage` are
  output inventory and traceability.
- `Setup` (categories + `Agriculture Settings`) and `Master Data` (core entities)
  are both reference data.
- The `reporting` module ships its own Sidebar/Workspace that also links
  `Surveyor Productivity`.

## 7. Approaches considered

- **A. Five PDCA phase sections** (`PLAN`, `DO`, `CHECK`, `ACT`, `REFERENCE`).
  Rejected: the user does not want PDCA labels in the sidebar, and the phases would
  be a third level over the existing groups.
- **B. Phase-prefixed sections** (`PLAN · Mapping & Area`, `DO · Field Team`, …).
  Rejected: still puts PDCA text in the sidebar.
- **C. Fourteen operational sections ordered by lifecycle, no PDCA labels.**
  Chosen. The lifecycle order gives the PDCA benefit; the labels stay operational.

## 8. Detailed design

### 8.1 Sidebar structure (Section → Link, no PDCA labels)

| # | Section | Links (display label → DocType/URL) |
|---|---|---|
| 1 | *(Home)* | Home |
| 2 | **Mapping & Area** | Farm, Farm Plot, Plant Geotag, Waypoint |
| 3 | **Season & Planting** | Planting Record, Activity Plan → `Rencana Kegiatan`, Weather & Advisory → URL |
| 4 | **Production Planning** | Production Plan, Yield Forecast, Harvest Schedule, Production Variance (Report) |
| 5 | **Agronomy** | Crop Observation, Soil Test, Plant Health Assessment, Crop Nutrient Plan, Crop Treatment Plan |
| 6 | **Field Team** | Surveyor, Surveyor Assignment → `Penugasan`, Device |
| 7 | **Field Activities & Labor** | Farm Activity, Labor Attendance |
| 8 | **Inputs & Procurement** | Farm Purchase Order, Input Stock Record, Input Stock Balance |
| 9 | **Equipment, Irrigation & Pest** | Equipment Maintenance, Irrigation Log, Pest and Disease Log |
| 10 | **Cost & KPI** | Farm Expense, Farm Cost Sheet |
| 11 | **WebGIS & Legal** | WebGIS (URL), Share WebGIS, Export Job, Permits → `Perizinan` |
| 12 | **Harvest & Sales** | Harvest Record, Farm Sales Order |
| 13 | **Post-Harvest & Traceability** | Post Harvest Batch, Harvest Quality Inspection, Packaging Record, Storage Location, Storage Movement, Product Traceability (Report) |
| 14 | **Master Data** | Crop, Crop Season, Farm Input, Farm Equipment, Farm Worker, Soil Type, Crop Category, Farm Activity Type, Farm Input Category, Harvest Grade, Equipment Category, Extension Officer → `Penyuluh`, Farmer Group → `Kelompok Tani` |
| 15 | **Settings** | Agriculture Settings |

All section breaks: `icon` present, `indent = 1`, `child = 0`. All links: `child = 1`,
`indent = 1`, `link_to` unchanged. Home keeps `indent = 0`.

### 8.2 Label changes (display only)

| Current label | New label | DocType stays |
|---|---|---|
| Penugasan | Surveyor Assignment | `Penugasan` |
| Penyuluh | Extension Officer | `Penyuluh` |
| Kelompok Tani | Farmer Group | `Kelompok Tani` |
| Rencana Kegiatan | Activity Plan | `Rencana Kegiatan` |
| Perizinan | Permits | `Perizinan` |
| Cuaca & Advisory | Weather & Advisory | URL `/desk/cuaca-advisory` |

### 8.3 Duplicate removal

`Farm` and `Farm Plot` stay only in **Mapping & Area**. They are removed from
**Master Data**. No other link is duplicated across sections.

### 8.4 Sesi Surveyor removal scope

| Area | Action |
|---|---|
| DocType | Delete `doctype/sesi_surveyor/` (JSON, controller, `__init__.py`, tests). |
| `Titik Track` | Remove the `sesi` Link field. Keep `surveyor`, `waktu`, `kecepatan`, `longitude`, `latitude`, `akurasi`, `client_uuid`. |
| APIs | Remove `get_surveyor_route` and `get_surveyor_sessions` from `field_api/api/gis.py`; remove their `override_whitelisted_methods` entries in `hooks.py`. Remove helpers/imports used only by them. Keep `get_surveyor_live` and `get_devices`. |
| Report | Delete `report/surveyor_productivity/` (JSON/PY/JS/`__init__.py`). |
| Reporting module | Remove the `Surveyor Productivity` link from `reporting/sidebar/reporting/reporting.json` and `reporting/workspace/reporting/reporting.json`; keep `Plant Geotag Validation`. |
| Main sidebar/workspace | Remove the `Sesi Surveyor` link; no `Surveyor Productivity` link exists in the main sidebar. |
| Frontend | Delete `components/webgis/RouteDialog.vue`, its import/button/state in `pages/webgis/WebgisPage.vue`, `components/monitoring/SurveyorRoutePanel.vue` + test (unused). Remove `getSurveyorRoute` / `getSurveyorSessions` and their types from `api/monitoring.ts`; remove mock fixtures/handlers/tests. Keep `getSurveyorLive` and `SurveyorLiveList`. Remove now-unused route helpers only if nothing else uses them. |
| Tests | Update frontend tests (monitoring/mock/route panel) and `waypoint/test_waypoint.py` cleanup lists. Remove backend references in tests/seeds. |
| Demo | Remove `Sesi Surveyor` blocks and `sesi` fields in `demo/seed_demo.py` and `demo/seed_semangka_melon.py`; remove `Surveyor Productivity` from `demo/seed_reporting.py`. Keep `Titik Track` rows (without `sesi`) so live map demo still works. |
| Docs | Update `agriculture_docs.html` (navigation, report table, WebGIS monitoring text, menu map, PDCA section) and `frontend/README.md`. |
| Patch | Add `patches/v1_0/remove_sesi_surveyor.py` to force-delete the DocType and Report if they still exist, remove the `Titik Track.sesi` DocField defensively, and clear cache. Append to `patches.txt`. |
| Data | `bench migrate` drops the `Sesi Surveyor` table and the `sesi` column. Backup required. |

### 8.5 Workspace alignment

The main Workspace cards mirror the 15 sidebar sections (Home is the workspace
itself). Update `links` and `content` so every card is referenced exactly once and
no card points at `Sesi Surveyor` or `Surveyor Productivity`.

- Rename `Peta & Wilayah` → **Mapping & Area**, `WebGIS & Legalitas` →
  **WebGIS & Legal**, `Production` → **Production Planning**, `Lapangan` →
  **Field Team** (Surveyor, Surveyor Assignment, Device).
- Add **Season & Planting**, **Field Activities & Labor**, **Inputs & Procurement**,
  **Equipment, Irrigation & Pest**, **Cost & KPI** (Farm Expense, Farm Cost Sheet,
  Farm Profitability), **Harvest & Sales**, **Master Data**, **Settings**.
- Keep **Agronomy** and **Post-Harvest & Traceability**.
- Remove the separate **Financial** card (Farm Profitability moves into Cost & KPI).
- The cards are a dashboard, **not a strict 1:1** with sidebar sections: report links
  useful on the dashboard stay on the card. `Production Planning` keeps
  **Harvest Summary Report** and **Crop Yield Analysis**; `Cost & KPI` includes
  **Farm Profitability**. The sidebar stays operational (no extra report links).
- `content` references every card label; no hidden card and no duplicate.
- Array order and `link_count` recomputed; `modified` bumped.

### 8.6 Reporting module alignment

Remove the `Surveyor Productivity` link from both files and recompute the Reporting
workspace's `link_count`. Bump `modified`. Do not restructure the Reporting module.

### 8.7 Documentation / PDCA

Update `page/agriculture_docs/agriculture_docs.html`:

- Section 1: describe the new sidebar order.
- Section 10: remove `Surveyor Productivity`.
- Section 11: remove `Sesi Surveyor` from the surveyor list; state that live
  position remains available from `Titik Track`.
- Section 15 (PDCA): keep the cycle explanation and add a small mapping table that
  shows which sidebar sections belong to Plan / Do / Check / Act. This is the only
  place PDCA labels appear.
- Section 15.5: replace the old “additive menu” table with the new menu map.

**PDCA mapping for the docs table** (a section may span phases; the table names its
primary phase(s)):

| Fase | Section utama | Catatan |
|---|---|---|
| **Plan** | Mapping & Area, Season & Planting, Production Planning, Agronomy (rencana) | Mapping defines the area; planting/production/agronomy plans |
| **Do** | Field Team, Field Activities & Labor, Inputs & Procurement, Equipment/Irrigation/Pest, Cost & KPI (pengeluaran) | Execution, inputs, equipment, field cost |
| **Check** | Agronomy (observasi/uji), WebGIS & Legal, Cost & KPI (analisis) | Monitoring, validation, reporting |
| **Act** | Harvest & Sales, Post-Harvest & Traceability | Harvest follow-through, quality, traceability |
| **Reference** | Master Data, Settings | Outside the cycle |

`Agronomy` and `Cost & KPI` intentionally appear in more than one phase; the docs
will say so instead of forcing one phase per section.

### 8.8 Migration/cleanup patch

`remove_sesi_surveyor.execute()`:

1. If `DocType` `Sesi Surveyor` exists, `frappe.delete_doc("DocType", "Sesi Surveyor", force=True, ignore_missing=True)`.
2. If `Report` `Surveyor Productivity` exists, `frappe.delete_doc("Report", "Surveyor Productivity", force=True, ignore_missing=True)`.
3. If `DocField` `Titik Track.sesi` still exists, delete it and clear cache.
4. `frappe.clear_cache()`.

The patch is a safety net; `bench migrate` should already remove the orphaned standard
DocType/report and sync the `Titik Track` field.

### 8.9 Frontend behavior after removal

- The WebGIS sidebar action **Rute Surveyor** disappears.
- The surveyor live list / device layer remains.
- No API call to `get_surveyor_route` / `get_surveyor_sessions` remains in source.
- Run `npm --prefix apps/agriculture_management/frontend run build` (or
  `cd frontend && npm run build`). This regenerates the live bundle under
  `agriculture_management/public/agriculture_management/**` and the served HTML.
  Commit the live build so the served app no longer ships the removed UI.
- Do **not** hand-edit `public/`. Do **not** touch `public/geotag_das/**`: it is the
  stale old-app build, not served, and out of scope. Exclude it from source greps.

### 8.10 Tests and verification

- Frontend: `npm --prefix apps/agriculture_management/frontend run test` green after
  removing/updating monitoring, mock, and component tests.
- Python: `python3 -m py_compile` over changed files.
- JSON: parse every edited Sidebar/Workspace/Reporting JSON.
- DocType audit: every remaining doctype folder has a controller.
- Grep: no `Sesi Surveyor`, `sesi_surveyor`, `get_surveyor_route`,
  `get_surveyor_sessions`, or `Surveyor Productivity` in active source. Exclude
  `public/geotag_das/`, historical `.superpowers/` files, and old design docs.
- After the frontend build, confirm the live bundle under
  `public/agriculture_management/` no longer contains `Rute Surveyor`,
  `get_surveyor_route`, or `get_surveyor_sessions`.
- Migrate (user-run): `bench migrate`, `clear-cache`, `restart`; verify
  `Sesi Surveyor` is gone, `Titik Track` has no `sesi` field, the sidebar matches,
  and the live map still works.

## 9. Files likely touched

- `agriculture_management/agriculture_management/sidebar/agriculture_management/agriculture_management.json`
- `agriculture_management/agriculture_management/workspace/agriculture_management/agriculture_management.json`
- `agriculture_management/reporting/sidebar/reporting/reporting.json`
- `agriculture_management/reporting/workspace/reporting/reporting.json`
- `agriculture_management/agriculture_management/doctype/sesi_surveyor/` (delete)
- `agriculture_management/agriculture_management/doctype/titik_track/titik_track.json`
- `agriculture_management/agriculture_management/doctype/waypoint/test_waypoint.py`
- `agriculture_management/agriculture_management/report/surveyor_productivity/` (delete)
- `agriculture_management/field_api/api/gis.py`
- `agriculture_management/hooks.py`
- `agriculture_management/patches/v1_0/remove_sesi_surveyor.py` (new)
- `agriculture_management/patches.txt`
- `agriculture_management/agriculture_management/page/agriculture_docs/agriculture_docs.html`
- `frontend/src/api/monitoring.ts`
- `frontend/src/api/mock/server.ts`
- `frontend/src/api/mock/fixtures/monitoring.ts`
- `frontend/src/api/monitoring.test.ts`
- `frontend/src/api/mock/server.test.ts`
- `frontend/src/api/mock/fixtures/monitoring.test.ts`
- `frontend/src/components/webgis/RouteDialog.vue` (delete)
- `frontend/src/components/monitoring/SurveyorRoutePanel.vue` + test (delete)
- `frontend/src/pages/webgis/WebgisPage.vue`
- `frontend/README.md`
- `demo/seed_demo.py` (package path `agriculture_management/demo/seed_demo.py`)
- `demo/seed_semangka_melon.py`
- `demo/seed_reporting.py`
- `agriculture_management/public/agriculture_management/**` (generated by the build)
- `agriculture_management/www/agriculture-management.html` (generated/updated by the build)

## 10. Builder calls (settled during review)

These are implementation calls, not product decisions; they are recorded so the plan
does not have to guess.

- **PDCA docs table:** use the mapping in §8.7. A section can appear in more than one
  phase (`Agronomy`, `Cost & KPI`); document that instead of forcing one phase.
- **Built frontend:** rebuild and commit the live bundle under
  `public/agriculture_management/` (and the served HTML). Leave the stale
  `public/geotag_das/` untouched and exclude it from greps.
- **Workspace cards:** not a strict 1:1 with the sidebar. Keep `Harvest Summary Report`
  and `Crop Yield Analysis` on the Production Planning card; put `Farm Profitability`
  in Cost & KPI.
- **Workspace `content`:** show every card (no hidden cards). A long page is
  acceptable; the sidebar is the primary navigation.
- **Unused components:** `SurveyorRoutePanel.vue` + test are deleted;
  `SurveyorLiveList` may stay (it only depends on `getSurveyorLive`).
- **Helpers:** delete frontend/before helpers used only by the removed route dialog.
- **Report:** `Surveyor Productivity` is removed, not rewritten against `Titik Track`.
- **Mobile:** no mobile source changes are needed.

## 10a. Assumptions left for the builder

- Exact Workspace row/column layout, icon choices per section, and the wording of the
  docs table cells are layout/copy calls.
- If the frontend build produces a hash change in `www/agriculture-management.html`,
  commit it with the generated assets.

## 11. Acceptance criteria

- [ ] Sidebar has the 14 sections in §8.1, 2 levels, English labels, icons, indent.
- [ ] No `PLAN`/`DO`/`CHECK`/`ACT` text in the sidebar.
- [ ] `Farm`/`Farm Plot` appear only in Mapping & Area.
- [ ] `Sesi Surveyor` DocType, report, route/session APIs, UI, hooks, tests, seeds,
      and links are gone; live map still works.
- [ ] `Surveyor Assignment` (Penugasan) and `Surveyor` share Field Team.
- [ ] Input Stock and Post-Harvest remain separate.
- [ ] Setup is merged into Master Data; Settings is separate.
- [ ] Workspace + Reporting menus have no dead/duplicate cards.
- [ ] PDCA mapping appears in `agriculture_docs` only (per §8.7).
- [ ] Frontend tests pass; Python compiles; JSON valid.
- [ ] Live frontend bundle rebuilt and committed; served UI has no `Rute Surveyor`
      button and no route/session API calls.
- [ ] Migrate patch runs cleanly (user-run).