# PDCA-Oriented Sidebar Redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the Agriculture Management Desk navigation as a 14-section, two-level lifecycle-ordered sidebar, remove Sesi Surveyor and its direct dependents, align Workspace/Reporting menus, and document the PDCA mapping in the `agriculture-docs` page.

**Architecture:** Config-driven for navigation (standard Sidebar/Workspace JSON), targeted removal for the Sesi Surveyor feature (DocType, report, route/session APIs, frontend UI), plus a defensive migrate patch. No new runtime engine or DocType is introduced.

**Tech Stack:** Frappe/ERPNext v16, Python 3, Vue 3 + TypeScript + Vitest, Vite.

**Spec:** `docs/superpowers/specs/2026-12-15-pdca-sidebar-redesign-design.md`

## Global Constraints

- Sidebar is exactly two levels: Section Break → Link. Never add PDCA phase headers or nesting.
- No `PLAN` / `DO` / `CHECK` / `ACT` labels in Sidebar or Workspace.
- English display labels only; DocType names are unchanged (`Penugasan`, `Penyuluh`, `Kelompok Tani`, `Rencana Kegiatan`, `Perizinan`, `Cuaca & Advisory`).
- Keep `get_surveyor_live` and `get_devices`; keep `Titik Track` without `sesi`.
- Keep Input Stock and Post-Harvest as separate sections.
- Do not edit `public/geotag_das/`; it is stale and out of scope.
- Rebuild the live frontend bundle under `public/agriculture_management/` and commit it.
- Bump `modified` in every edited standard Sidebar/Workspace/Reporting JSON.
- Do not rename DocTypes or change mobile source.

## Review Focus

- The served frontend bundle must stop calling removed APIs; source-only removal is not enough.
- Removing a DocType drops its table; the patch must be safe and idempotent.
- Reporting and Workspace must not keep dead links to `Sesi Surveyor` or `Surveyor Productivity`.
- Farm/Farm Plot must not be duplicated across sidebar sections.
- Live map (`get_surveyor_live`, `get_devices`) must keep working after route/session removal.

---

### Task 1: Restructure the Sidebar JSON

**Files:**
- Modify: `agriculture_management/agriculture_management/sidebar/agriculture_management/agriculture_management.json`
- Test: inline Python validation in the step (no committed test harness for standard JSON)

**Interfaces:**
- Produces: sidebar `items` list with the 14 sections in design §8.1. Each Section Break has `icon`, `indent = 1`, `child = 0`. Each Link has `child = 1`, `indent = 1`, `link_to` unchanged.

- [ ] **Step 1: Write the failing validation check**

Run a Python snippet that asserts:
- section labels in order are `Mapping & Area`, `Season & Planting`, `Production Planning`, `Agronomy`, `Field Team`, `Field Activities & Labor`, `Inputs & Procurement`, `Equipment, Irrigation & Pest`, `Cost & KPI`, `WebGIS & Legal`, `Harvest & Sales`, `Post-Harvest & Traceability`, `Master Data`, `Settings`;
- `Sesi Surveyor` is absent;
- `Farm` and `Farm Plot` appear once;
- every Section Break has an `icon` and `indent == 1`;
- every non-Home Link has `child == 1` and `indent == 1`.

Expected: FAIL (current sidebar has 15 sections, mixed labels, Sesi Surveyor, duplicate Farm/Farm Plot).

- [ ] **Step 2: Rewrite the `items` list**

Use the table in design §8.1. Section icons: Mapping & Area=`map`, Season & Planting=`sprout`, Production Planning=`chart-bar`, Agronomy=`sprout`, Field Team=`users`, Field Activities & Labor=`users`, Inputs & Procurement=`package`, Equipment/Irrigation & Pest=`tractor`, Cost & KPI=`chart-bar`, WebGIS & Legal=`map-pinned`, Harvest & Sales=`wheat`, Post-Harvest & Traceability=`package`, Master Data=`database`, Settings=`settings`. Keep the existing `Home` item first with `indent=0`, `child=0`. Set `modified` to the current timestamp.

- [ ] **Step 3: Re-run the validation check**

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add agriculture_management/agriculture_management/sidebar/agriculture_management/agriculture_management.json
git commit -m "refactor(nav): lifecycle-ordered two-level sidebar"
```

---

### Task 2: Align the Main Workspace

**Files:**
- Modify: `agriculture_management/agriculture_management/workspace/agriculture_management/agriculture_management.json`
- Test: inline Python validation

**Interfaces:**
- Consumes: section labels from Task 1.
- Produces: workspace `links` and `content` with no `Sesi Surveyor`, no duplicate card, every `content` card name present in `links`, and correct `link_count`.

- [ ] **Step 1: Write the failing validation check**

Assert:
- no Link with `link_to == "Sesi Surveyor"`;
- card labels are unique;
- every card name in `content` exists as a Card Break label in `links`;
- every Card Break label appears in `content` (no hidden card);
- each Card Break `link_count` equals the number of links that follow it.

Expected: FAIL (current workspace has `Sesi Surveyor`; `Lapangan` mixes several sections; `Financial` is separate).

- [ ] **Step 2: Rewrite cards and content**

Create cards mirroring design §8.5:
`Mapping & Area`, `Season & Planting`, `Production Planning`, `Agronomy`, `Field Team`, `Field Activities & Labor`, `Inputs & Procurement`, `Equipment, Irrigation & Pest`, `Cost & KPI`, `WebGIS & Legal`, `Harvest & Sales`, `Post-Harvest & Traceability`, `Master Data`, `Settings`.

Card contents:
- Mapping & Area: Farm, Farm Plot, Plant Geotag, Waypoint
- Season & Planting: Planting Record, Activity Plan (`Rencana Kegiatan`), Weather & Advisory (URL)
- Production Planning: Production Plan, Yield Forecast, Harvest Schedule, Production Variance, Harvest Summary Report, Crop Yield Analysis
- Agronomy: Crop Observation, Soil Test, Plant Health Assessment, Crop Nutrient Plan, Crop Treatment Plan
- Field Team: Surveyor, Surveyor Assignment (`Penugasan`), Device
- Field Activities & Labor: Farm Activity, Labor Attendance
- Inputs & Procurement: Farm Purchase Order, Input Stock Record, Input Stock Balance
- Equipment, Irrigation & Pest: Equipment Maintenance, Irrigation Log, Pest and Disease Log
- Cost & KPI: Farm Expense, Farm Cost Sheet, Farm Profitability
- WebGIS & Legal: WebGIS (URL), Share WebGIS, Export Job, Permits (`Perizinan`)
- Harvest & Sales: Harvest Record, Farm Sales Order
- Post-Harvest & Traceability: Post Harvest Batch, Harvest Quality Inspection, Packaging Record, Storage Location, Storage Movement, Product Traceability
- Master Data: Crop, Crop Season, Farm Input, Farm Equipment, Farm Worker, Soil Type, Crop Category, Farm Activity Type, Farm Input Category, Harvest Grade, Equipment Category, Extension Officer (`Penyuluh`), Farmer Group (`Kelompok Tani`)
- Settings: Agriculture Settings

Update `content` so every card is referenced once, in rows of three where possible. Recompute `link_count`. Bump `modified`.

- [ ] **Step 3: Re-run the validation check**

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add agriculture_management/agriculture_management/workspace/agriculture_management/agriculture_management.json
git commit -m "refactor(nav): align workspace cards with the new sidebar"
```

---

### Task 3: Remove Surveyor Productivity from the Reporting Module

**Files:**
- Modify: `agriculture_management/reporting/sidebar/reporting/reporting.json`
- Modify: `agriculture_management/reporting/workspace/reporting/reporting.json`
- Test: inline Python validation

- [ ] **Step 1: Write the failing validation check**

Assert neither file contains the string `Surveyor Productivity`, and that the Reporting workspace `link_count` still equals the number of links per card.

Expected: FAIL.

- [ ] **Step 2: Remove the link and recompute counts**

Delete the `Surveyor Productivity` Link item from the Reporting sidebar. Delete the corresponding Link from the Reporting workspace and decrement/recompute its card `link_count`. Keep `Plant Geotag Validation`. Bump `modified` in both files.

- [ ] **Step 3: Re-run the validation check**

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add agriculture_management/reporting/sidebar/reporting/reporting.json agriculture_management/reporting/workspace/reporting/reporting.json
git commit -m "refactor(reporting): drop Surveyor Productivity link"
```

---

### Task 4: Remove Sesi Surveyor from the Backend

**Files:**
- Delete: `agriculture_management/agriculture_management/doctype/sesi_surveyor/` (whole folder)
- Delete: `agriculture_management/agriculture_management/report/surveyor_productivity/` (whole folder)
- Modify: `agriculture_management/agriculture_management/doctype/titik_track/titik_track.json`
- Modify: `agriculture_management/agriculture_management/doctype/waypoint/test_waypoint.py`
- Modify: `agriculture_management/field_api/api/gis.py`
- Modify: `agriculture_management/hooks.py`
- Create: `agriculture_management/patches/v1_0/remove_sesi_surveyor.py`
- Modify: `agriculture_management/patches.txt`

**Interfaces:**
- Removes: `get_surveyor_route(surveyor, tanggal)`, `get_surveyor_sessions(surveyor, dari, sampai)`, helper `_iso_date`.
- Keeps: `get_surveyor_live()`, `get_devices()`, `Titik Track` without `sesi`.

- [ ] **Step 1: Write the failing validation check**

Assert:
- `doctype/sesi_surveyor` and `report/surveyor_productivity` do not exist;
- `titik_track.json` has no `sesi` field;
- `gis.py` has no `def get_surveyor_route` / `def get_surveyor_sessions`;
- `hooks.py` has no mappings for those methods;
- active source (excluding `public/`, `.superpowers/`, historical docs) contains no `Sesi Surveyor` / `sesi_surveyor`.

Expected: FAIL.

- [ ] **Step 2: Delete the folders and edit the files**

- `git rm -r` the two folders.
- Remove the `sesi` DocField object from `titik_track.json` and its `field_order` entry.
- In `waypoint/test_waypoint.py`, remove `"Sesi Surveyor"` from `KEPT_DOCTYPES`.
- In `gis.py`, delete `_iso_date`, `get_surveyor_route`, and `get_surveyor_sessions`; remove `add_days`/`getdate` imports only if no other code uses them.
- In `hooks.py`, delete the two `override_whitelisted_methods` entries.
- Add the patch:

```python
import frappe

def execute():
    if frappe.db.exists("DocType", "Sesi Surveyor"):
        frappe.delete_doc("DocType", "Sesi Surveyor", force=True, ignore_missing=True)
    if frappe.db.exists("Report", "Surveyor Productivity"):
        frappe.delete_doc("Report", "Surveyor Productivity", force=True, ignore_missing=True)
    if frappe.db.exists("DocField", {"parent": "Titik Track", "fieldname": "sesi"}):
        frappe.db.delete("DocField", {"parent": "Titik Track", "fieldname": "sesi"})
    frappe.clear_cache()
```

- Append `agriculture_management.patches.v1_0.remove_sesi_surveyor` to `patches.txt`.

- [ ] **Step 3: Run verification**

Run `python3 -m py_compile` on `gis.py`, `hooks.py`, the patch, and `waypoint/test_waypoint.py`; parse `titik_track.json`; re-run the validation check. Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add -A agriculture_management/agriculture_management/doctype/sesi_surveyor \
  agriculture_management/agriculture_management/report/surveyor_productivity \
  agriculture_management/agriculture_management/doctype/titik_track/titik_track.json \
  agriculture_management/agriculture_management/doctype/waypoint/test_waypoint.py \
  agriculture_management/field_api/api/gis.py agriculture_management/hooks.py \
  agriculture_management/patches/v1_0/remove_sesi_surveyor.py agriculture_management/patches.txt
git commit -m "refactor(backend): remove Sesi Surveyor and route/session APIs"
```

---

### Task 5: Remove the Frontend Route/Session UI and Rebuild

**Files:**
- Modify: `frontend/src/api/monitoring.ts`
- Modify: `frontend/src/api/mock/server.ts`
- Modify: `frontend/src/api/mock/fixtures/monitoring.ts`
- Modify: `frontend/src/pages/webgis/WebgisPage.vue`
- Delete: `frontend/src/components/webgis/RouteDialog.vue`
- Delete: `frontend/src/components/monitoring/SurveyorRoutePanel.vue`
- Delete: `frontend/src/components/monitoring/SurveyorRoutePanel.test.ts`
- Modify tests: `frontend/src/api/monitoring.test.ts`, `frontend/src/api/mock/server.test.ts`, `frontend/src/api/mock/fixtures/monitoring.test.ts`
- Generated: `agriculture_management/public/agriculture_management/**`, `agriculture_management/www/agriculture-management.html`

**Interfaces:**
- Removes: types `SurveyorRouteSummary`, `SurveyorRoute`, `SessionStatus`, `SurveyorSession`, `SurveyorDailyCoverage`, `SurveyorSessionsResult`, `SessionQuery`; functions `getSurveyorRoute`, `getSurveyorSessions`.
- Keeps: `SurveyorLive`, `getSurveyorLive`, `subscribeSurveyorLive`, `SURVEYOR_LIVE_EVENT`.

- [ ] **Step 1: Update the frontend tests first**

Remove route/session cases from `monitoring.test.ts`, `server.test.ts`, and `fixtures/monitoring.test.ts`; delete `SurveyorRoutePanel.test.ts`. Keep live-feed tests.

Expected: tests referencing removed code fail until source is updated.

- [ ] **Step 2: Remove the source**

- `monitoring.ts`: delete the route/session interfaces and the two functions; keep live-feed code.
- `mock/fixtures/monitoring.ts`: delete `makeSurveyorRoute`, `makeSurveyorSessions`, `sessionsForDate`, and their type imports; keep live fixtures.
- `mock/server.ts`: remove the import, `getSurveyorRoute`, `getSurveyorSessions`, and their map entries.
- `WebgisPage.vue`: remove the `RouteDialog` import, `routeOpen`/`routeData`/`routePoint`, `onRoutePick`, the route overlay block, the “Rute Surveyor” button, and the `<RouteDialog>` element; remove `pointCollection`/`lineCoordinates` imports if now unused.
- Delete `RouteDialog.vue`, `SurveyorRoutePanel.vue`, `SurveyorRoutePanel.test.ts`.

- [ ] **Step 3: Run the frontend tests**

Run: `npm --prefix apps/agriculture_management/frontend run test`
Expected: PASS (all remaining tests green).

- [ ] **Step 4: Rebuild the live bundle**

Run: `npm --prefix apps/agriculture_management/frontend run build`
Expected: build succeeds; `public/agriculture_management/` and the served HTML are regenerated. If stale hashed chunks remain in the output dir, remove them so the old code is not served.

- [ ] **Step 5: Verify the built bundle**

Grep `agriculture_management/public/agriculture_management/` for `get_surveyor_route`, `get_surveyor_sessions`, and `Rute Surveyor`. Expected: no matches. Do not grep `public/geotag_das/`.

- [ ] **Step 6: Commit**

```bash
git add frontend/src agriculture_management/public/agriculture_management agriculture_management/www/agriculture-management.html
git commit -m "refactor(webgis): remove surveyor route/session UI and rebuild"
```

---

### Task 6: Clean Demo Seeders and README

**Files:**
- Modify: `agriculture_management/demo/seed_demo.py`
- Modify: `agriculture_management/demo/seed_semangka_melon.py`
- Modify: `agriculture_management/demo/seed_reporting.py`
- Modify: `frontend/README.md`

- [ ] **Step 1: Write the failing validation check**

Assert those files contain no `Sesi Surveyor`, `sesi_surveyor`, or `Surveyor Productivity`.

Expected: FAIL.

- [ ] **Step 2: Remove the blocks**

- In both demo seeders, delete the `Sesi Surveyor` insert and the `"sesi": sesi.name` line from each `Titik Track` insert. Keep the `Titik Track` rows.
- In `seed_reporting.py`, remove `("Surveyor Productivity", "Sesi Surveyor")` and `"Surveyor Productivity"` from the WebGIS group.
- In `frontend/README.md`, remove `Sesi Surveyor` from the feature list.

- [ ] **Step 3: Verify and commit**

Run `python3 -m py_compile` on the demo files and re-run the validation check. Expected: PASS.

```bash
git add agriculture_management/demo frontend/README.md
git commit -m "chore(demo): drop Sesi Surveyor references"
```

---

### Task 7: Update the `agriculture-docs` Page

**Files:**
- Modify: `agriculture_management/agriculture_management/page/agriculture_docs/agriculture_docs.html`

- [ ] **Step 1: Write the failing validation check**

Assert the HTML:
- no longer contains `Sesi Surveyor` or `Surveyor Productivity`;
- contains the new section names (`Mapping & Area`, `Production Planning`, `Field Team`, `Inputs & Procurement`, `Post-Harvest & Traceability`, `Master Data`, `Settings`);
- contains a PDCA mapping table with `Plan`, `Do`, `Check`, `Act`, and `Reference`.

Expected: FAIL.

- [ ] **Step 2: Edit the page**

- Section 1: describe the new sidebar order.
- Section 10: remove the `Surveyor Productivity` row.
- Section 11: remove `Sesi Surveyor`; state that live position remains from `Titik Track`.
- Section 15: add/refresh the PDCA mapping table from design §8.7. This is the only place PDCA labels appear.
- Section 15.5: replace the old additive-menu table with the new menu map.

- [ ] **Step 3: Verify and commit**

Re-run the validation check. Expected: PASS.

```bash
git add agriculture_management/agriculture_management/page/agriculture_docs/agriculture_docs.html
git commit -m "docs: document the lifecycle-ordered sidebar and PDCA mapping"
```

---

### Task 8: Final Verification

- [ ] **Step 1: Run all checks**

```bash
npm --prefix apps/agriculture_management/frontend run test
python3 -m py_compile <changed python files>
```

Parse every edited JSON. Run the doctype controller audit (every folder has a matching `.py`). Grep active source for removed symbols, excluding `public/geotag_das/`, `.superpowers/`, and old design docs.

- [ ] **Step 2: Fix any failures and commit**

Commit fixes with a clear message.

- [ ] **Step 3: Report to the user**

Summarize: sidebar sections, removed feature, files, commits, and the migrate commands:
`bench --site <site> migrate && bench --site <site> clear-cache && bench restart`.
Recommend a backup before migrate because the `Sesi Surveyor` table and `Titik Track.sesi` column are dropped.

---

## Self-Review

- **Spec coverage:** Tasks 1–3 cover the sidebar/workspace/reporting structure; Task 4 covers backend removal + patch; Task 5 covers frontend removal + rebuild; Task 6 covers seeds/README; Task 7 covers the docs page; Task 8 verifies. All §8 items are represented.
- **Step scan:** Each step has a checkable result (validation pass/fail, test pass, build output, commit). No step says “handle edge cases” or leaves a signature undefined.
- **Type consistency:** The frontend removal names match the types/functions in `monitoring.ts`; the backend removal names match `gis.py`/`hooks.py`. The `Titik Track.sesi` removal is consistent across JSON, patch, and seeds.
- **Review Focus:** Built-bundle check (Task 5 Step 5), DocType drop patch (Task 4), dead links (Tasks 2–3), Farm/Farm Plot duplication (Task 1), live map preservation (Task 4 Interfaces).
- **Proportion:** The plan names files, interfaces, and checks; it does not transcribe the sidebar JSON or the frontend component bodies.