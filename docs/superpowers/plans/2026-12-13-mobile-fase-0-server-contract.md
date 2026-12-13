# Fase 0 — Server Contract (Multi-Doctype Sync + Farmer Bundle) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Frappe mobile API accept record types beyond `Plant Geotag`, and serve a role-aware bundle so a petani account can read its own farms and master data.

**Architecture:** Generalise `mobile.sync_batch` from a single-doctype gate into a per-doctype handler registry, each handler owning idempotency + validation + create. Add a `Farm.owner_user` link so `mobile.get_bundle` can branch: a farm-owning user gets a farmer bundle (their farms/plots/seasons + master), everyone else keeps the surveyor bundle.

**Tech Stack:** Frappe v16, ERPNext 16, MariaDB, Python 3.10+; `bench --site dev16.local`.

**Spec:** `/home/jafarsidik/.opencode/plan/2026-12-13-mobile-field-capture-farmer-surveyor-design.md`

## Global Constraints

- Dev bench `/home/jafarsidik/myapps-v16`, app `apps/agriculture_management`, site `dev16.local`.
- All `frappe.db.sql` uses parameterized `%(key)s` bindings — no f-strings/`.format()`.
- Server and mobile client ship in lockstep; mobile payload keys are `farm_plot_id` / `crop_id`.
- New idempotency key on every syncable doctype is `client_uuid` (Data, unique).
- Backend test runner: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`.
- After any backend Python change: restart web by `kill -TERM <gunicorn master pid>` then `bench --site dev16.local clear-cache` (bench execute hides real errors; read the full log's first traceback).
- Reject reasons are Bahasa-facing codes; unknown doctype stays terminal (`unsupported_doctype`).

## Review Focus

- **Whitelisted doctype, foreign farm** → a `Farm Activity`/`Harvest Record` payload naming a farm the user does not own is `rejected` (`farm_not_owned`); it is never created.
- **Same `client_uuid`, different doctype** → idempotency is per doctype; it must not look up a `Plant Geotag` when the item is a `Farm Activity`.
- **Farmer with no farms** → `get_bundle` returns an empty-but-valid farmer bundle (`plots: []`), never an error.
- **Unknown/removed doctype from an older client** → `unsupported_doctype`, terminal (no retry loop), and the row is marked rejected.
- **`Harvest Record` missing a required link (planting record/season/crop)** → `rejected` with a specific reason; never a half-written doc.

---

### Task 1: Add `client_uuid` to Farm Activity and Harvest Record

**Files:**
- Modify: `agriculture_management/agriculture_management/doctype/farm_activity/farm_activity.json`
- Modify: `agriculture_management/agriculture_management/doctype/harvest_record/harvest_record.json`
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Produces: field `client_uuid` (Data, unique, read-only) on `Farm Activity` and `Harvest Record`, so `sync_batch` can dedupe per doctype.

- [ ] **Step 1: Write the failing test**

```python
def test_syncable_doctypes_have_unique_client_uuid():
    from frappe import get_meta
    for doctype in ("Farm Activity", "Harvest Record"):
        field = get_meta(doctype).get_field("client_uuid")
        assert field is not None, doctype
        assert field.unique, doctype
```

- [ ] **Step 2: Run test to verify it fails**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: FAIL — `field is None` for `Farm Activity`.

- [ ] **Step 3: Implement the field**

Add a `client_uuid` field (fieldtype `Data`, `unique: 1`, `read_only: 1`, `no_copy: 1`) to both doctype JSON files, placed in their first section. Run `bench --site dev16.local migrate`.

- [ ] **Step 4: Run test to verify it passes**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add agriculture_management/agriculture_management/doctype/farm_activity/farm_activity.json \
        agriculture_management/agriculture_management/doctype/harvest_record/harvest_record.json \
        agriculture_management/geotag_das/tests/test_mobile_api.py
git commit -m "feat(mobile-api): client_uuid on Farm Activity and Harvest Record"
```

---

### Task 2: Add `Farm.owner_user` (farmer ownership)

**Files:**
- Modify: `agriculture_management/agriculture_management/doctype/farm/farm.json`
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Produces: `Farm.owner_user` (Link → `User`). A user who owns ≥1 Farm is treated as a petani by `get_bundle`.

- [ ] **Step 1: Write the failing test**

```python
def test_farm_has_owner_user():
    field = frappe.get_meta("Farm").get_field("owner_user")
    assert field is not None
    assert field.options == "User"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: FAIL — `field is None`.

- [ ] **Step 3: Implement the field**

Add `owner_user` (Link, options `User`, in the main/owner section, near `owner_name`) to `farm.json`. Run `bench --site dev16.local migrate`.

- [ ] **Step 4: Run test to verify it passes**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add agriculture_management/agriculture_management/doctype/farm/farm.json
git commit -m "feat(farm): owner_user link for petani bundle"
```

---

### Task 3: Generalise `sync_batch` into a per-doctype handler registry

**Files:**
- Modify: `agriculture_management/geotag_das/api/mobile.py` (`_sync_one`, add registry + helpers)
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Consumes: `client_uuid` fields (Task 1).
- Produces:
  - `_SYNC_HANDLERS: dict[str, SyncHandler]` where `SyncHandler` exposes `validate(payload, ctx) -> list[str]` and `create(payload, ctx) -> str`.
  - `_sync_one(item, user, farm_names, settings)` returns the existing `{client_uuid, status, reasons, server_name?}` shape; duplicate lookup is `frappe.db.get_value(doctype, {"client_uuid": client_uuid}, "name")` using the item's own doctype.

- [ ] **Step 1: Write the failing test**

```python
def test_sync_batch_uses_generic_dispatcher(mobile_ctx):
    # Plant Geotag still works, and an unknown doctype is terminal (not a crash).
    ok = call_sync_batch(mobile_ctx, [plant_item(client_uuid="pg-1")])
    assert ok["results"][0]["status"] == "accepted"

    bad = call_sync_batch(mobile_ctx, [{"client_uuid": "x-1", "doctype": "Nope", "payload": {}}])
    assert bad["results"][0]["reasons"] == ["unsupported_doctype"]

def test_duplicate_is_per_doctype(mobile_ctx):
    item = plant_item(client_uuid="dup-1")
    call_sync_batch(mobile_ctx, [item])
    again = call_sync_batch(mobile_ctx, [item])
    assert again["results"][0]["status"] == "duplicate"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: FAIL — `Plant Geotag` path still hard-codes the doctype gate (or the registry does not exist).

- [ ] **Step 3: Implement the registry**

Refactor `_sync_one`: after validating `client_uuid`, look up `handler = _SYNC_HANDLERS.get(doctype)`; if missing, `mark_rejected` + return `unsupported_doctype`. Move the current Plant Geotag duplicate/validate/create into `_sync_plant_geotag` exposing `validate`/`create`. Keep `_validate_payload` and `_create_plant` as the handler's internals. Add `"Plant Geotag": _sync_plant_geotag` to `_SYNC_HANDLERS`.

- [ ] **Step 4: Run test to verify it passes**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: PASS (all existing `test_mobile_api` cases still pass).

- [ ] **Step 5: Restart web + clear cache**

Run: `kill -TERM <gunicorn master pid>`; wait; `bench --site dev16.local clear-cache`.

- [ ] **Step 6: Commit**

```bash
git add agriculture_management/geotag_das/api/mobile.py agriculture_management/geotag_das/tests/test_mobile_api.py
git commit -m "refactor(mobile-api): per-doctype sync handler registry"
```

---

### Task 4: `Farm Activity` sync handler

**Files:**
- Modify: `agriculture_management/geotag_das/api/mobile.py`
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Consumes: registry (Task 3), `Farm.owner_user` (Task 2).
- Produces: `_sync_farm_activity` registered under `"Farm Activity"`. Payload keys: `farm`, `farm_plot`, `activity_type`, `activity_date` (ISO), `status` (default `Completed`), `season?`, `planting_record?`, `notes?`, `lat?`, `lon?`, `attachment?`, `device_id`.

- [ ] **Step 1: Write the failing test**

```python
def test_farm_activity_synced_and_idempotent(mobile_ctx):
    item = {
        "client_uuid": "fa-1",
        "doctype": "Farm Activity",
        "payload": {
            "farm": mobile_ctx["farm"],
            "farm_plot": mobile_ctx["plot"],
            "activity_type": mobile_ctx["activity_type"],
            "activity_date": "2026-12-13",
            "status": "Completed",
            "device_id": mobile_ctx["device_id"],
        },
    }
    first = call_sync_batch(mobile_ctx, [item])["results"][0]
    assert first["status"] == "accepted", first
    assert frappe.db.exists("Farm Activity", {"client_uuid": "fa-1"})
    assert call_sync_batch(mobile_ctx, [item])["results"][0]["status"] == "duplicate"

def test_farm_activity_foreign_farm_rejected(mobile_ctx):
    item = {  # farm the user does not own
        "client_uuid": "fa-2", "doctype": "Farm Activity",
        "payload": {"farm": "NOT-MINE", "farm_plot": mobile_ctx["plot"],
                    "activity_type": mobile_ctx["activity_type"],
                    "activity_date": "2026-12-13", "device_id": mobile_ctx["device_id"]},
    }
    assert call_sync_batch(mobile_ctx, [item])["results"][0]["reasons"] == ["farm_not_owned"]
    assert not frappe.db.exists("Farm Activity", {"client_uuid": "fa-2"})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: FAIL — `Farm Activity` still reports `unsupported_doctype`.

- [ ] **Step 3: Implement `_sync_farm_activity`**

`validate`: require `farm` in `ctx.farm_names` (else `farm_not_owned`), `farm_plot` belongs to that farm, `activity_type` exists, `activity_date` parses; return reason codes. `create`: `frappe.get_doc({...}).insert(ignore_permissions=True)` with `client_uuid`, `farm`, `farm_plot`, `activity_type`, `activity_date`, `season`/`planting_record` if present, `notes`, `status`. Register in `_SYNC_HANDLERS`.

- [ ] **Step 4: Run test to verify it passes**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: PASS.

- [ ] **Step 5: Restart web + clear cache, then commit**

Run: `kill -TERM <master pid>`; `bench --site dev16.local clear-cache`

```bash
git add agriculture_management/geotag_das/api/mobile.py agriculture_management/geotag_das/tests/test_mobile_api.py
git commit -m "feat(mobile-api): Farm Activity sync handler"
```

---

### Task 5: `Harvest Record` sync handler

**Files:**
- Modify: `agriculture_management/geotag_das/api/mobile.py`
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Consumes: registry (Task 3).
- Produces: `_sync_harvest_record` registered under `"Harvest Record"`. Payload keys: `farm`, `farm_plot`, `crop`, `season`, `planting_record`, `harvest_date` (ISO), `yield_unit` (default `Kg`), `net_weight`, `status` (default `Draft`), `notes?`, `attachment?`, `device_id`.

- [ ] **Step 1: Write the failing test**

```python
def test_harvest_record_synced(mobile_ctx):
    item = {
        "client_uuid": "hr-1", "doctype": "Harvest Record",
        "payload": {
            "farm": mobile_ctx["farm"], "farm_plot": mobile_ctx["plot"],
            "crop": mobile_ctx["crop"], "season": mobile_ctx["season"],
            "planting_record": mobile_ctx["planting_record"],
            "harvest_date": "2026-12-13", "yield_unit": "Kg", "net_weight": 120,
            "status": "Draft", "device_id": mobile_ctx["device_id"],
        },
    }
    assert call_sync_batch(mobile_ctx, [item])["results"][0]["status"] == "accepted"
    assert frappe.db.exists("Harvest Record", {"client_uuid": "hr-1"})

def test_harvest_record_missing_required_link_rejected(mobile_ctx):
    item = {"client_uuid": "hr-2", "doctype": "Harvest Record",
            "payload": {"farm": mobile_ctx["farm"], "farm_plot": mobile_ctx["plot"],
                        "crop": mobile_ctx["crop"],  # season/planting_record missing
                        "harvest_date": "2026-12-13", "device_id": mobile_ctx["device_id"]}}
    assert call_sync_batch(mobile_ctx, [item])["results"][0]["status"] == "rejected"
    assert not frappe.db.exists("Harvest Record", {"client_uuid": "hr-2"})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: FAIL — `unsupported_doctype`.

- [ ] **Step 3: Implement `_sync_harvest_record`**

`validate`: farm owned; `farm_plot` in farm; `crop`, `season`, `planting_record` exist and link consistently (else `missing_required_link`); `harvest_date` parses. `create`: insert with `client_uuid` + fields, `net_weight` → `total_net_weight`. Register in `_SYNC_HANDLERS`.

- [ ] **Step 4: Run test to verify it passes**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: PASS.

- [ ] **Step 5: Restart web + clear cache, then commit**

```bash
git add agriculture_management/geotag_das/api/mobile.py agriculture_management/geotag_das/tests/test_mobile_api.py
git commit -m "feat(mobile-api): Harvest Record sync handler"
```

---

### Task 6: Role-aware `get_bundle` (farmer bundle)

**Files:**
- Modify: `agriculture_management/geotag_das/api/mobile.py` (`get_bundle`)
- Test: `agriculture_management/geotag_das/tests/test_mobile_api.py`

**Interfaces:**
- Consumes: `Farm.owner_user` (Task 2).
- Produces: `get_bundle()` returns the **farmer bundle** when `frappe.db.exists("Farm", {"owner_user": session.user})`, else the surveyor bundle. Farmer bundle keys: `role: "petani"`, `farms: [{id, name, plots: [...]}]`, `seasons: [...]`, `crops: [...]`, `activity_types: [...]`, `inputs: [...]`, `validation_settings`, `server_time`, `bundle_version`. Surveyor bundle keeps `role: "surveyor"` plus the existing keys.

- [ ] **Step 1: Write the failing test**

```python
def test_farmer_bundle_for_farm_owner(mobile_ctx):
    # mobile_ctx farm has owner_user = the logged-in user
    result = get_bundle()
    assert result["role"] == "petani"
    assert [f["id"] for f in result["farms"]] == [mobile_ctx["farm"]]
    assert result["farms"][0]["plots"]  # at least one plot

def test_farmer_with_no_farms_gets_empty_bundle(mobile_ctx):
    frappe.db.set_value("Farm", mobile_ctx["farm"], "owner_user", None)
    result = get_bundle()
    assert result["role"] == "petani"
    assert result["farms"] == []  # empty, not an error
```

- [ ] **Step 2: Run test to verify it fails**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: FAIL — `KeyError: 'role'` / bundle still surveyor-shaped.

- [ ] **Step 3: Implement the branch**

At the top of `get_bundle`, resolve `owned = frappe.get_all("Farm", filters={"owner_user": session.user}, fields=["name"])`. If non-empty (or the user is a known petani), build the farmer bundle: farms + their `Farm Plot`s + `Crop Season`s for those farms + master (`Crop`, `Farm Activity Type`, `Farm Input`); return with `role: "petani"`. Otherwise keep the existing surveyor path and add `role: "surveyor"`. All queries keep `ignore_permissions=True` + parameterized filters.

- [ ] **Step 4: Run test to verify it passes**

Run: `bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_mobile_api`
Expected: PASS (surveyor cases unchanged, `role` present).

- [ ] **Step 5: Restart web + clear cache, then commit**

```bash
git add agriculture_management/geotag_das/api/mobile.py agriculture_management/geotag_das/tests/test_mobile_api.py
git commit -m "feat(mobile-api): role-aware get_bundle (farmer bundle)"
```

---

## Self-review notes

- **Spec coverage:** multi-doctype sync (Tasks 3–5), farmer ownership + bundle (Tasks 2, 6). Mobile tasks (generic outbox, role home, relaxed guards, catat screens) are **Plan 2** — this plan is the server half they ship with.
- **Fixture helper `mobile_ctx`** (farm/plot/crop/season/planting_record/activity_type/device/user) is assumed to exist or to be added in Task 1's test module; if absent, add it as a `setUpClass` fixture in `test_mobile_api.py` before Task 3.
- **Lockstep:** the mobile client must not send `Farm Activity`/`Harvest Record` until Plan 2 lands; `Plant Geotag` keeps working throughout.
