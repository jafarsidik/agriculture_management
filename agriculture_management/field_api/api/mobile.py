"""Endpoint sinkronisasi aplikasi lapangan Geotag DAS.

Publik lewat ``override_whitelisted_methods``: ``geotag_das.api.mobile.*`` dan
``geotag_das.api.auth.login_device``.
"""

import hashlib
import json
import os
import time
from dataclasses import dataclass

import frappe
from frappe.auth import get_login_attempt_tracker
from frappe.utils import cstr, flt, getdate
from frappe.utils.password import check_password

from . import _mobile
from ._utils import haversine_m, parse_json, point_in_polygon


@frappe.whitelist(allow_guest=True, methods=["POST"])
def login_device(username, password, device_id, device_info=None):
    """Autentikasi Field Officer + perangkat; terbitkan Bearer hanya bila device disetujui."""
    username = cstr(username).strip()
    device_id = cstr(device_id).strip()
    if not username or not password or not device_id:
        frappe.throw("username, password, dan device_id wajib diisi.", frappe.ValidationError)

    # `__Auth` mencocokkan nama dengan collation case-insensitive, sehingga
    # variasi huruf pada username harus memakai satu kunci pelacak yang sama.
    canonical_user = cstr(frappe.db.get_value("User", username, "name") or username).strip()
    keys = [canonical_user]
    request_ip = getattr(frappe.local, "request_ip", None)
    if request_ip and cstr(request_ip) != canonical_user:
        keys.append(cstr(request_ip))
    trackers = [get_login_attempt_tracker(key, raise_locked_exception=False) for key in keys]

    # Endpoint guest memeriksa password langsung, jadi pakai pelacak percobaan
    # login bawaan Frappe (user + IP) agar tidak menjadi oracle password.
    if any(not tracker.is_user_allowed() for tracker in trackers):
        frappe.throw(
            "Terlalu banyak percobaan login. Coba lagi beberapa saat lagi.",
            frappe.AuthenticationError,
        )
    try:
        check_password(username, password)
    except frappe.AuthenticationError:
        for tracker in trackers:
            tracker.add_failure_attempt()
        raise
    for tracker in trackers:
        tracker.add_success_attempt()

    user = frappe.db.get_value(
        "User", canonical_user, ["name", "full_name", "enabled"], as_dict=True
    )
    if not user or not user.enabled:
        frappe.throw("Akun tidak aktif.", frappe.PermissionError)

    field_officer = _mobile.resolve_field_user(user.name)

    info = ""
    if isinstance(device_info, dict):
        info = " · ".join(
            cstr(device_info.get(key)).strip()
            for key in ("manufacturer", "model", "os_version", "app_version")
            if cstr(device_info.get(key)).strip()
        )
    device = frappe.db.get_value(
        "Device",
        {"device_id": device_id},
        ["name", "device_id", "status", "user", "field_officer"],
        as_dict=True,
    )
    if device and device.get("user") and device["user"] != user.name:
        frappe.throw("Perangkat ini terdaftar untuk pengguna lain.", frappe.PermissionError)
    if not device:
        doc = frappe.get_doc(
            {
                "doctype": "Device",
                "device_id": device_id,
                "user": user.name,
                "field_officer": field_officer["name"],
                "status": "pending",
                "info": info[:140],
            }
        ).insert(ignore_permissions=True)
        device = {
            "name": doc.name,
            "device_id": device_id,
            "status": "pending",
            "user": user.name,
            "field_officer": field_officer["name"],
        }
    elif not device.get("user"):
        frappe.db.set_value("Device", device["name"], "user", user.name)
        device["user"] = user.name

    company = province = kabupaten = ""
    assignment = _mobile.current_assignment(field_officer["name"])
    if assignment:
        farm = frappe.db.get_value(
            "Farm",
            assignment["farm"],
            ["farm_name", "province", "location", "perizinan"],
            as_dict=True,
        )
        if farm:
            province = cstr(farm.province)
            kabupaten = cstr(farm.location)
            if farm.perizinan:
                company = cstr(
                    frappe.db.get_value("Perizinan", farm.perizinan, "entitas") or ""
                )

    roles = frappe.get_roles(user.name)
    role = (
        "AG Field Officer"
        if "AG Field Officer" in roles
        else next((item for item in roles if item not in ("All", "Guest", "Desk User")), "")
    )

    token = ""
    if device["status"] == "approved":
        token = _mobile.issue_bearer_token(user.name)

    return {
        "token": token,
        "user": {
            "id": user.name,
            "name": field_officer["nama"],
            "full_name": user.full_name or field_officer["nama"],
            "role": role,
            "company": company,
            "province": province,
            "kabupaten": kabupaten,
        },
        "role": role,
        "device": {
            "id": device_id,
            "status": _mobile.device_status_label(device["status"]),
            "reason": cstr(
                frappe.db.get_value("Device", device["name"], "reason") or ""
            ),
        },
    }


@frappe.whitelist()
def get_bundle(since=None):
    """Kirim penugasan aktif + geometri + master ke perangkat (bundle penuh)."""
    field_officer = _mobile.resolve_field_user()
    device = _mobile.resolve_device_for_user(field_officer["user"])
    if not device or device["status"] != "approved":
        frappe.throw("Device Field Officer belum disetujui.", frappe.PermissionError)

    assignment = _mobile.current_assignment(field_officer["name"])
    if not assignment:
        frappe.throw("AG Field Officer belum punya penugasan.", frappe.ValidationError)

    sk_name = assignment["farm"]
    sk = None
    farm = frappe.db.get_value(
        "Farm",
        sk_name,
        ["farm_name", "province", "location", "perizinan"],
        as_dict=True,
    )
    company = ""
    if farm and farm.perizinan:
        company = cstr(frappe.db.get_value("Perizinan", farm.perizinan, "entitas") or "")

    plots = frappe.get_all(
        "Farm Plot",
        filters={"farm": sk_name},
        fields=["name", "plot_name", "plot_code", "boundary", "bbox", "target_plants", "current_crop"],
        order_by="name asc",
        ignore_permissions=True,
    )
    plot_names = [row["name"] for row in plots]

    # Plot -> crops mapping: the plot's `current_crop`, plus every crop on its
    # Planting Records. The mobile crop picker uses this to show only what fits.
    crops_by_plot: dict[str, list[str]] = {}
    if plot_names:
        for row in frappe.get_all(
            "Planting Record",
            filters={"farm_plot": ["in", plot_names]},
            fields=["farm_plot", "crop"],
            order_by="creation desc",
            ignore_permissions=True,
        ):
            crop = cstr(row.get("crop"))
            if not crop:
                continue
            entry = crops_by_plot.setdefault(row.get("farm_plot"), [])
            if crop not in entry:
                entry.append(crop)
    for plot in plots:
        current = cstr(plot.get("current_crop"))
        if current:
            entry = crops_by_plot.setdefault(plot["name"], [])
            if current not in entry:
                entry.insert(0, current)

    planted_by_plot = {}
    if plot_names:
        for row in frappe.db.sql(
            """
            SELECT farm_plot, COUNT(*) AS total
            FROM `tabPlant Geotag`
            WHERE farm_plot IN %(plots)s AND IFNULL(status_validasi, '') != 'Ditolak'
            GROUP BY farm_plot
            """,
            {"plots": tuple(plot_names)},
            as_dict=True,
        ):
            planted_by_plot[row.farm_plot] = int(row.total)

    plots_payload = []
    for plot in plots:
        boundary, boundary_error = _bundle_boundary(plot["boundary"])
        plots_payload.append(
            {
                "id": plot["name"],
                "name": cstr(plot["plot_code"] or plot["plot_name"]),
                "boundary": boundary,
                "boundary_error": boundary_error,
                "target": int(plot["target_plants"] or 0),
                "planted": planted_by_plot.get(plot["name"], 0),
                "crop_id": (crops_by_plot.get(plot["name"]) or [None])[0],
                "crop_ids": crops_by_plot.get(plot["name"], []),
            }
        )

    plants = []
    if plot_names:
        plants = frappe.get_all(
            "Plant Geotag",
            filters={
                "farm_plot": ["in", plot_names],
                "status_validasi": ["!=", "Ditolak"],
            },
            fields=["name", "farm_plot", "crop", "longitude", "latitude", "kondisi"],
            order_by="modified desc",
            limit_page_length=_mobile.MAX_BUNDLE_PLANTS,
            ignore_permissions=True,
        )

    crops = frappe.get_all(
        "Crop",
        fields=["name", "crop_name", "kategori"],
        order_by="crop_name asc",
        ignore_permissions=True,
    )

    target_total = sum(int(plot["target_plants"] or 0) for plot in plots)
    planted_total = sum(planted_by_plot.get(plot["name"], 0) for plot in plots)

    bundle = {
        "role": "field_officer",
        "assignment": {
            "farm": sk_name,
            "company": company,
            "province": cstr(farm.province) if farm else "",
            "kabupaten": cstr(farm.location) if farm else "",
            "logo_url": cstr(frappe.conf.get("geotag_das_logo_url") or ""),
            "logo_sha256": cstr(frappe.conf.get("geotag_das_logo_sha256") or ""),
        },
        "plots": plots_payload,
        "crops": [
            {"id": row["name"], "name": row["crop_name"], "max_distance_m": 3}
            for row in crops
        ],
        "existing_plants": [
            {
                "id": row["name"],
                "farm_plot_id": cstr(row["farm_plot"]),
                "crop_id": cstr(row["crop"]),
                "lat": flt(row["latitude"]),
                "lon": flt(row["longitude"]),
                "status": cstr(row["kondisi"]),
            }
            for row in plants
            if _known_coordinate(row["longitude"], row["latitude"])
        ],
        "rkp_summary": {
            "target": target_total,
            "planted": planted_total,
            "remaining": max(0, target_total - planted_total),
            "by_plot": [
                {
                    "plot_id": plot["name"],
                    "target": int(plot["target_plants"] or 0),
                    "planted": planted_by_plot.get(plot["name"], 0),
                }
                for plot in plots
            ],
        },
        "validation_settings": _mobile.validation_settings(),
        "server_time": _mobile.now_iso(),
    }
    bundle.update(_bundle_master(sk_name, plots_payload))
    bundle["bundle_version"] = _bundle_version(sk_name, plots, plants)
    return bundle


def _bundle_master(farm_name, plots_payload):
    """Master pencatatan untuk field officer, dibatasi ke kebun penugasan."""
    farm = frappe.db.get_value(
        "Farm", farm_name, ["name", "farm_name", "province", "location"], as_dict=True
    ) or frappe._dict(name=farm_name)
    seasons = frappe.get_all(
        "Crop Season",
        filters={"farm": farm_name},
        fields=["name", "season_name", "season_code", "farm", "year", "season_type", "status"],
        order_by="name asc",
        ignore_permissions=True,
    )
    planting_records = frappe.get_all(
        "Planting Record",
        filters={"farm": farm_name},
        fields=["name", "farm", "farm_plot", "crop", "season", "planting_date",
                "expected_harvest", "status", "estimated_yield"],
        order_by="planting_date desc",
        ignore_permissions=True,
    )
    plans = frappe.get_all(
        "Rencana Kegiatan",
        filters={"farm": farm_name, "status": ["!=", "Dibatalkan"]},
        fields=["name", "farm", "farm_plot", "activity_type", "planned_date", "status",
                "season", "planting_record", "priority", "estimated_cost", "notes",
                "actual_date"],
        order_by="planned_date asc",
        ignore_permissions=True,
    )
    activity_types = frappe.get_all(
        "Farm Activity Type",
        fields=["name", "activity_name", "activity_category"],
        order_by="activity_name asc", ignore_permissions=True,
    )
    inputs = frappe.get_all(
        "Farm Input",
        fields=["name", "input_name", "input_code", "input_type"],
        order_by="input_name asc", ignore_permissions=True,
    )
    workers = frappe.get_all(
        "Farm Worker",
        fields=["name", "worker_name", "worker_code", "worker_type", "daily_wage_rate", "status"],
        order_by="worker_name asc", ignore_permissions=True,
    )
    grades = frappe.get_all(
        "Harvest Grade",
        fields=["name", "grade_name", "grade_code"],
        order_by="grade_name asc", ignore_permissions=True,
    )
    units = frappe.get_all("UOM", fields=["name"], order_by="name asc", ignore_permissions=True)
    plan_items = frappe.db.sql(
        """
        SELECT ppi.name, pp.name AS production_plan, ppi.farm_plot, ppi.crop,
               ppi.target_qty, ppi.unit, ppi.target_harvest_date
        FROM `tabProduction Plan Item` ppi
        INNER JOIN `tabProduction Plan` pp ON ppi.parent = pp.name
        WHERE pp.farm = %(farm)s AND pp.docstatus < 2
        ORDER BY pp.name, ppi.idx
        """,
        {"farm": farm_name},
        as_dict=True,
    )
    harvest_schedules = frappe.get_all(
        "Harvest Schedule",
        filters={"farm": farm_name},
        fields=["name", "farm_plot", "crop", "planned_date", "window_end",
                "estimated_qty", "unit", "status"],
        order_by="planned_date asc",
        ignore_permissions=True,
    )
    storage_locations = frappe.get_all(
        "Storage Location",
        filters={"is_active": 1},
        fields=["name", "location_name"],
        order_by="location_name asc",
        ignore_permissions=True,
    )
    harvest_records = frappe.get_all(
        "Harvest Record",
        filters={"farm": farm_name},
        fields=["name", "farm_plot", "crop", "harvest_date", "total_net_weight",
                "yield_unit", "status"],
        order_by="harvest_date desc, creation desc",
        limit_page_length=50,
        ignore_permissions=True,
    )
    post_harvest_batches = frappe.get_all(
        "Post Harvest Batch",
        filters={"farm": farm_name},
        fields=["name", "trace_code", "harvest_record", "farm_plot", "crop",
                "batch_date", "harvest_date", "quantity", "unit", "grade",
                "storage_location", "status"],
        order_by="batch_date desc, creation desc",
        limit_page_length=50,
        ignore_permissions=True,
    )

    return {
        "farms": [{
            "id": farm_name,
            "name": cstr(farm.get("farm_name")) or farm_name,
            "province": cstr(farm.get("province")),
            "location": cstr(farm.get("location")),
            "plots": plots_payload,
        }],
        "seasons": [
            {"id": r["name"], "name": cstr(r["season_name"]), "code": cstr(r["season_code"]),
             "farm": r["farm"], "year": r["year"], "season_type": cstr(r["season_type"]),
             "status": cstr(r["status"])}
            for r in seasons
        ],
        "activity_types": [
            {"id": r["name"], "name": cstr(r["activity_name"]), "category": cstr(r["activity_category"])}
            for r in activity_types
        ],
        "inputs": [
            {"id": r["name"], "name": cstr(r["input_name"]), "code": cstr(r["input_code"]), "type": cstr(r["input_type"])}
            for r in inputs
        ],
        "planting_records": [
            {"id": r["name"], "farm": r["farm"], "farm_plot": r["farm_plot"], "crop": r["crop"],
             "season": r["season"], "planting_date": cstr(r["planting_date"]),
             "expected_harvest": cstr(r["expected_harvest"]), "status": cstr(r["status"]),
             "estimated_yield": flt(r["estimated_yield"])}
            for r in planting_records
        ],
        "workers": [
            {"id": r["name"], "name": cstr(r["worker_name"]), "code": cstr(r["worker_code"]),
             "type": cstr(r["worker_type"]), "wage_rate": flt(r["daily_wage_rate"]), "status": cstr(r["status"])}
            for r in workers
        ],
        "harvest_grades": [
            {"id": r["name"], "name": cstr(r["grade_name"]), "code": cstr(r["grade_code"])}
            for r in grades
        ],
        "units": [r["name"] for r in units],
        "plans": [
            {"id": r["name"], "farm": r["farm"], "farm_plot": r["farm_plot"],
             "activity_type": r["activity_type"], "planned_date": cstr(r["planned_date"]),
             "status": cstr(r["status"]), "season": r["season"], "planting_record": r["planting_record"],
             "priority": cstr(r["priority"]), "estimated_cost": flt(r["estimated_cost"]),
             "notes": cstr(r["notes"]), "actual_date": cstr(r["actual_date"])}
            for r in plans
        ],
        "production_plan_items": [
            {"id": r["name"], "production_plan": r["production_plan"], "farm_plot": r["farm_plot"],
             "crop": cstr(r["crop"]), "target_qty": flt(r["target_qty"]), "unit": cstr(r["unit"]),
             "target_harvest_date": cstr(r["target_harvest_date"])}
            for r in plan_items
        ],
        "harvest_schedules": [
            {"id": r["name"], "farm_plot": r["farm_plot"], "crop": cstr(r["crop"]),
             "planned_date": cstr(r["planned_date"]), "window_end": cstr(r["window_end"]),
             "estimated_qty": flt(r["estimated_qty"]), "unit": cstr(r["unit"]), "status": cstr(r["status"])}
            for r in harvest_schedules
        ],
        "storage_locations": [
            {"id": r["name"], "name": cstr(r["location_name"]) or r["name"]}
            for r in storage_locations
        ],
        "harvest_records": [
            {"id": r["name"], "farm_plot": r["farm_plot"], "crop": cstr(r["crop"]),
             "harvest_date": cstr(r["harvest_date"]), "net_weight": flt(r["total_net_weight"]),
             "unit": cstr(r["yield_unit"]), "status": cstr(r["status"])}
            for r in harvest_records
        ],
        "post_harvest_batches": [
            {"id": r["name"], "trace_code": cstr(r["trace_code"]), "harvest_record": cstr(r["harvest_record"]),
             "farm_plot": r["farm_plot"], "crop": cstr(r["crop"]), "batch_date": cstr(r["batch_date"]),
             "harvest_date": cstr(r["harvest_date"]), "quantity": flt(r["quantity"]), "unit": cstr(r["unit"]),
             "grade": cstr(r["grade"]), "storage_location": cstr(r["storage_location"]), "status": cstr(r["status"])}
            for r in post_harvest_batches
        ],
    }


def _bundle_boundary(value):
    """Boundary bundle: JSON rusak jadi kosong + penanda, bukan gagal seluruh bundle."""
    if not value:
        return "", False
    parsed = parse_json(value)
    if isinstance(parsed, (dict, list)):
        return parsed, False
    frappe.logger("geotag_das").warning("Boundary tidak valid; dikirim kosong ke bundle.")
    return "", True


def _json_or_empty(value):
    if not value:
        return ""
    if isinstance(value, str):
        return json.loads(value)
    return value


def _bundle_version(farm_name, plots, plants):
    payload = json.dumps(
        {
            "farm": farm_name,
            "plots": [row["name"] for row in plots],
            "plants": [row["name"] for row in plants],
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


MAX_SYNC_ITEMS = 100


@frappe.whitelist()
def sync_batch(items=None):
    """Terima batch item lapangan; verdict per item, idempoten per client_uuid."""
    if isinstance(items, str):
        items = json.loads(items)
    if not isinstance(items, list):
        frappe.throw("items harus berupa list.", frappe.ValidationError)
    if len(items) > MAX_SYNC_ITEMS:
        frappe.throw(f"Maksimal {MAX_SYNC_ITEMS} item per batch.", frappe.ValidationError)

    field_user = _mobile.resolve_field_user()
    farm_names = set(_mobile.field_farm_names(field_user))
    settings = _mobile.validation_settings()
    ctx = SyncContext(user=field_user, farm_names=farm_names, settings=settings)

    results = []
    for item in items:
        # Savepoint per item: kegagalan di tengah materialisasi tidak boleh
        # meninggalkan Tanaman setengah jadi yang mengunci client_uuid.
        frappe.db.savepoint("sync_item")
        try:
            results.append(_sync_one(item, ctx))
        except Exception:
            frappe.db.rollback(save_point="sync_item")
            client_uuid = cstr(item.get("client_uuid")).strip() if isinstance(item, dict) else ""
            frappe.logger("geotag_das").warning(
                f"Item sync ditolak (invalid_item): {client_uuid or '(tanpa uuid)'}"
            )
            if _mobile.valid_client_uuid(client_uuid):
                _mobile.mark_rejected(client_uuid, ["invalid_item"])
            results.append(
                {"client_uuid": client_uuid, "status": "rejected", "reasons": ["invalid_item"]}
            )
    return {"results": results}


@dataclass
class SyncContext:
    """Konteks satu batch: user yang login, farm yang berhak, dan setelan validasi."""

    user: object
    farm_names: set
    settings: dict


def _sync_one(item, ctx):
    if not isinstance(item, dict):
        return {"client_uuid": "", "status": "rejected", "reasons": ["invalid_item"]}
    client_uuid = cstr(item.get("client_uuid")).strip()
    doctype = cstr(item.get("doctype")).strip()
    payload = item.get("payload") or {}

    if not client_uuid:
        return {"client_uuid": "", "status": "rejected", "reasons": ["client_uuid_missing"]}
    if not _mobile.valid_client_uuid(client_uuid):
        return {
            "client_uuid": client_uuid,
            "status": "rejected",
            "reasons": ["invalid_client_uuid"],
        }

    # Registry per doctype: tiap jenis dokumen punya validasi & materialisasi sendiri,
    # dan idempotensi (client_uuid) dicek pada doctype yang benar.
    handler = _SYNC_HANDLERS.get(doctype)
    if handler is None:
        _mobile.mark_rejected(client_uuid, ["unsupported_doctype"])
        return {
            "client_uuid": client_uuid,
            "status": "rejected",
            "reasons": ["unsupported_doctype"],
        }

    existing = frappe.db.get_value(doctype, {"client_uuid": client_uuid}, "name")
    if existing:
        _mobile.clear_rejected(client_uuid)
        return {
            "client_uuid": client_uuid,
            "server_name": existing,
            "status": "duplicate",
            "reasons": ["duplicate_client_uuid"],
        }

    if not isinstance(payload, dict):
        _mobile.mark_rejected(client_uuid, ["invalid_payload"])
        return {"client_uuid": client_uuid, "status": "rejected", "reasons": ["invalid_payload"]}

    reasons, name = handler(payload, ctx, client_uuid)
    if reasons:
        _mobile.mark_rejected(client_uuid, reasons)
        return {"client_uuid": client_uuid, "status": "rejected", "reasons": reasons}

    if name and frappe.db.has_column(doctype, "assigned_officer"):
        # Catat petugas yang menginput (user login perangkat).
        frappe.db.set_value(doctype, name, "assigned_officer", frappe.session.user)

    _mobile.clear_rejected(client_uuid)
    return {"client_uuid": client_uuid, "server_name": name, "status": "accepted", "reasons": []}


def _validate_payload(payload, field_officer, farm_names, settings, device):
    reasons = []

    lat, lon = payload.get("lat"), payload.get("lon")
    try:
        lat, lon = float(lat), float(lon)
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError
    except (TypeError, ValueError):
        return ["invalid_coordinates"]
    # 0,0 adalah sentinel data kosong pada data lama; jangan simpan capture
    # baru dengan koordinat yang sama, terutama saat petak tidak punya
    # boundary sehingga pemeriksaan dalam petak dilewati.
    if not _known_coordinate(lon, lat):
        return ["invalid_coordinates"]

    sha = cstr(payload.get("photo_sha256")).strip().lower()
    if not sha:
        reasons.append("photo_sha256_missing")
    elif len(sha) != 64 or any(ch not in "0123456789abcdef" for ch in sha):
        reasons.append("photo_sha256_invalid")

    if payload.get("mock_flagged") and settings["block_mock_location"]:
        reasons.append("mock_location_blocked")

    try:
        accuracy = float(payload.get("accuracy_m"))
    except (TypeError, ValueError):
        reasons.append("accuracy_missing")
    else:
        if accuracy > float(settings["max_accuracy_m"]):
            reasons.append("accuracy_exceeded")

    if payload.get("clock_drift_flagged") and settings.get("block_clock_drift"):
        reasons.append("clock_drift_exceeded")

    plot_name = cstr(payload.get("farm_plot_id")).strip()
    plot = frappe.db.get_value(
        "Farm Plot", plot_name, ["name", "farm", "boundary"], as_dict=True
    )
    if not plot or plot.farm not in farm_names:
        reasons.append("plot_not_found")
        return reasons

    boundary = _json_or_empty(plot.boundary)
    if boundary and not point_in_polygon(lon, lat, boundary):
        reasons.append("outside_plot")

    crop = cstr(payload.get("crop_id")).strip()
    if not crop or not frappe.db.exists("Crop", crop):
        reasons.append("plant_type_not_in_plot")
        return reasons

    max_distance = _max_distance_for(crop, settings)
    try:
        claimed = float(payload.get("distance_confirmed_m"))
    except (TypeError, ValueError):
        claimed = None
    if claimed is not None and claimed > max_distance:
        reasons.append("distance_exceeded")

    nearest = _nearest_plant_distance(plot.name, lon, lat)
    if nearest is not None and nearest > max_distance:
        reasons.append("too_far_from_existing_plant")

    return reasons


def _max_distance_for(crop, settings):
    # Crop tidak menyimpan jarak tanam; pakai default 3 m.
    return 3.0


def _nearest_plant_distance(farm_plot, lon, lat):
    rows = frappe.get_all(
        "Plant Geotag",
        filters={"farm_plot": farm_plot, "status_validasi": ["!=", "Ditolak"]},
        fields=["longitude", "latitude"],
        ignore_permissions=True,
    )
    distances = [
        haversine_m(lon, lat, flt(row["longitude"]), flt(row["latitude"]))
        for row in rows
        if _known_coordinate(row["longitude"], row["latitude"])
    ]
    return min(distances) if distances else None


def _known_coordinate(longitude, latitude):
    """Titik 0,0 adalah sentinel data kosong, bukan lokasi tanam yang valid."""
    lon, lat = flt(longitude), flt(latitude)
    return not (abs(lon) < 1e-9 and abs(lat) < 1e-9)


def _create_plant(payload, field_officer, client_uuid):
    plot = frappe.db.get_value("Farm Plot", payload["farm_plot_id"], ["name"], as_dict=True)
    doc = frappe.get_doc(
        {
            "doctype": "Plant Geotag",
            "kode": _mobile.next_plant_kode(plot.name),
            "farm_plot": plot.name,
            "crop": payload["crop_id"],
            "kondisi": "Baik",
            "status_validasi": "Perlu Review",
            "longitude": flt(payload.get("lon")),
            "latitude": flt(payload.get("lat")),
            "client_uuid": client_uuid,
            "waktu_tanam": _mobile.to_frappe_datetime(payload.get("captured_wall_time")),
            "foto": [
                {
                    "client_uuid": client_uuid,
                    "sha256": cstr(payload.get("photo_sha256")).strip().lower(),
                    "waktu": _mobile.to_frappe_datetime(payload.get("captured_wall_time")),
                    "longitude": flt(payload.get("lon")),
                    "latitude": flt(payload.get("lat")),
                    "keterangan": " · ".join(
                        part
                        for part in (
                            cstr(payload.get("dms")).strip(),
                            cstr(payload.get("device_id")).strip(),
                        )
                        if part
                    )[:140],
                }
            ],
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    return doc.name


def _apply_plant_geotag(payload, ctx, client_uuid):
    """Validasi + materialisasi satu Plant Geotag (aturan geotag lengkap)."""
    device, reasons = _mobile.device_reasons(ctx.user, payload.get("device_id"))
    reasons = list(reasons)
    reasons.extend(_validate_payload(payload, ctx.user, ctx.farm_names, ctx.settings, device))
    if reasons:
        return reasons, None
    return [], _create_plant(payload, ctx.user, client_uuid)


def _validate_farm_activity(payload, ctx):
    farm = cstr(payload.get("farm")).strip()
    if not farm or farm not in ctx.farm_names:
        return ["farm_not_owned"]
    plot = cstr(payload.get("farm_plot")).strip()
    plot_farm = frappe.db.get_value("Farm Plot", plot, "farm") if plot else None
    if not plot_farm or plot_farm != farm:
        return ["plot_not_found"]
    activity_type = cstr(payload.get("activity_type")).strip()
    if not activity_type or not frappe.db.exists("Farm Activity Type", activity_type):
        return ["missing_required_link"]
    rencana = cstr(payload.get("rencana_kegiatan")).strip()
    if rencana and not frappe.db.exists("Rencana Kegiatan", rencana):
        return ["missing_required_link"]
    raw_date = payload.get("activity_date")
    if not raw_date:
        return ["missing_required_link"]
    try:
        getdate(raw_date)
    except (TypeError, ValueError):
        return ["invalid_activity_date"]
    return _validate_activity_children(payload)


def _child_rows(payload, key):
    """Return the list stored under `key`, ignoring anything that is not a list."""
    rows = payload.get(key)
    return rows if isinstance(rows, list) else []


def _validate_activity_children(payload):
    """Every worker/input/equipment row must point at an existing record."""
    reasons = []
    for row in _child_rows(payload, "worker"):
        if not isinstance(row, dict) or not frappe.db.exists(
            "Farm Worker", cstr(row.get("worker")).strip()
        ):
            reasons.append("missing_required_link")
    for row in _child_rows(payload, "inputs_used"):
        if not isinstance(row, dict) or not frappe.db.exists(
            "Farm Input", cstr(row.get("input_item")).strip()
        ):
            reasons.append("missing_required_link")
    for row in _child_rows(payload, "equipment_used"):
        if not isinstance(row, dict) or not frappe.db.exists(
            "Farm Equipment", cstr(row.get("equipment")).strip()
        ):
            reasons.append("missing_required_link")
    return reasons


def _validate_harvest_lines(payload):
    """Every harvest line must carry an existing grade and a positive gross weight."""
    for row in _child_rows(payload, "harvest_lines"):
        if not isinstance(row, dict):
            return ["invalid_payload"]
        grade = cstr(row.get("grade")).strip()
        if not grade or not frappe.db.exists("Harvest Grade", grade):
            return ["missing_required_link"]
        if flt(row.get("gross_weight")) <= 0:
            return ["missing_required_link"]
    return []


def _activity_workers(payload):
    return [
        {
            "worker": cstr(row.get("worker")).strip(),
            "role": cstr(row.get("role") or "General").strip(),
            "hours_worked": flt(row.get("hours_worked")),
            "wage_rate": flt(row.get("wage_rate")),
            "overtime_hours": flt(row.get("overtime_hours")),
            "overtime_rate": flt(row.get("overtime_rate")),
        }
        for row in _child_rows(payload, "worker")
        if isinstance(row, dict)
    ]


def _activity_inputs(payload):
    return [
        {
            "input_item": cstr(row.get("input_item")).strip(),
            "quantity": flt(row.get("quantity")),
            "unit": cstr(row.get("unit")).strip(),
            "rate": flt(row.get("rate")),
            "batch_no": cstr(row.get("batch_no")).strip() or None,
        }
        for row in _child_rows(payload, "inputs_used")
        if isinstance(row, dict)
    ]


def _activity_equipment(payload):
    return [
        {
            "equipment": cstr(row.get("equipment")).strip(),
            "usage_hours": flt(row.get("usage_hours")),
            "fuel_used": flt(row.get("fuel_used")),
            "notes": cstr(row.get("notes")).strip() or None,
        }
        for row in _child_rows(payload, "equipment_used")
        if isinstance(row, dict)
    ]


def _harvest_lines(payload):
    return [
        {
            "grade": cstr(row.get("grade")).strip(),
            "gross_weight": flt(row.get("gross_weight")),
            "tare_weight": flt(row.get("tare_weight")),
            "unit": cstr(row.get("unit") or "Kg").strip(),
            "market_price": flt(row.get("market_price")),
            "destination": cstr(row.get("destination")).strip() or None,
        }
        for row in _child_rows(payload, "harvest_lines")
        if isinstance(row, dict)
    ]


def _create_farm_activity(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Farm Activity",
            "client_uuid": client_uuid,
            "farm": cstr(payload.get("farm")).strip(),
            "farm_plot": cstr(payload.get("farm_plot")).strip(),
            "activity_type": cstr(payload.get("activity_type")).strip(),
            "activity_date": getdate(payload.get("activity_date")),
            "season": payload.get("season") or None,
            "planting_record": payload.get("planting_record") or None,
            "rencana_kegiatan": cstr(payload.get("rencana_kegiatan")).strip() or None,
            "status": payload.get("status") or "Completed",
            "notes": payload.get("notes") or None,
            "attachment": payload.get("attachment") or None,
            "worker": _activity_workers(payload),
            "inputs_used": _activity_inputs(payload),
            "equipment_used": _activity_equipment(payload),
            "latitude": flt(payload.get("lat")) if payload.get("lat") is not None else None,
            "longitude": flt(payload.get("lon")) if payload.get("lon") is not None else None,
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    if doc.get("rencana_kegiatan"):
        frappe.db.set_value(
            "Rencana Kegiatan",
            doc.rencana_kegiatan,
            {"status": "Selesai", "actual_date": doc.activity_date},
        )
    return doc.name


def _sync_farm_activity(payload, ctx, client_uuid):
    reasons = _validate_farm_activity(payload, ctx)
    if reasons:
        return reasons, None
    return [], _create_farm_activity(payload, client_uuid)


def _validate_harvest_record(payload, ctx):
    farm = cstr(payload.get("farm")).strip()
    if not farm or farm not in ctx.farm_names:
        return ["farm_not_owned"]
    plot = cstr(payload.get("farm_plot")).strip()
    plot_farm = frappe.db.get_value("Farm Plot", plot, "farm") if plot else None
    if not plot_farm or plot_farm != farm:
        return ["plot_not_found"]
    crop = cstr(payload.get("crop")).strip()
    season = cstr(payload.get("season")).strip()
    planting = cstr(payload.get("planting_record")).strip()
    if not crop or not frappe.db.exists("Crop", crop):
        return ["missing_required_link"]
    if not season or not frappe.db.exists("Crop Season", season):
        return ["missing_required_link"]
    if not planting or not frappe.db.exists("Planting Record", planting):
        return ["missing_required_link"]
    raw_date = payload.get("harvest_date")
    if not raw_date:
        return ["missing_required_link"]
    try:
        getdate(raw_date)
    except (TypeError, ValueError):
        return ["invalid_harvest_date"]
    return _validate_harvest_lines(payload)


def _create_harvest_record(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Harvest Record",
            "client_uuid": client_uuid,
            "farm": cstr(payload.get("farm")).strip(),
            "farm_plot": cstr(payload.get("farm_plot")).strip(),
            "crop": cstr(payload.get("crop")).strip(),
            "season": cstr(payload.get("season")).strip(),
            "planting_record": cstr(payload.get("planting_record")).strip(),
            "harvest_date": getdate(payload.get("harvest_date")),
            "yield_unit": payload.get("yield_unit") or "Kg",
            "total_net_weight": flt(payload.get("net_weight")),
            "status": payload.get("status") or "Draft",
            "notes": payload.get("notes") or None,
            "attachment": payload.get("attachment") or None,
            "harvest_lines": _harvest_lines(payload),
            "latitude": flt(payload.get("lat")) if payload.get("lat") is not None else None,
            "longitude": flt(payload.get("lon")) if payload.get("lon") is not None else None,
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    return doc.name


def _sync_harvest_record(payload, ctx, client_uuid):
    reasons = _validate_harvest_record(payload, ctx)
    if reasons:
        return reasons, None
    return [], _create_harvest_record(payload, client_uuid)


def _validate_farm_expense(payload, ctx):
    farm = cstr(payload.get("farm")).strip()
    if not farm or farm not in ctx.farm_names:
        return ["farm_not_owned"]
    if not payload.get("expense_date"):
        return ["missing_required_link"]
    if not cstr(payload.get("expense_category")).strip():
        return ["missing_required_link"]
    try:
        amount = float(payload.get("amount"))
    except (TypeError, ValueError):
        return ["missing_required_link"]
    if amount <= 0:
        return ["missing_required_link"]
    return []


def _create_farm_expense(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Farm Expense",
            "client_uuid": client_uuid,
            "farm": cstr(payload.get("farm")).strip(),
            "season": payload.get("season") or None,
            "expense_date": getdate(payload.get("expense_date")),
            "expense_category": cstr(payload.get("expense_category")).strip(),
            "description": payload.get("description") or None,
            "amount": flt(payload.get("amount")),
            "status": payload.get("status") or "Draft",
            "notes": payload.get("notes") or None,
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    return doc.name


def _sync_farm_expense(payload, ctx, client_uuid):
    reasons = _validate_farm_expense(payload, ctx)
    if reasons:
        return reasons, None
    return [], _create_farm_expense(payload, client_uuid)


def _validate_pest_log(payload, ctx):
    farm = cstr(payload.get("farm")).strip()
    if not farm or farm not in ctx.farm_names:
        return ["farm_not_owned"]
    plot = cstr(payload.get("farm_plot")).strip()
    plot_farm = frappe.db.get_value("Farm Plot", plot, "farm") if plot else None
    if not plot_farm or plot_farm != farm:
        return ["plot_not_found"]
    if not payload.get("tanggal"):
        return ["missing_required_link"]
    return []


def _create_pest_log(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Pest and Disease Log",
            "client_uuid": client_uuid,
            "farm": cstr(payload.get("farm")).strip(),
            "farm_plot": cstr(payload.get("farm_plot")).strip(),
            "planting_record": payload.get("planting_record") or None,
            "tanggal": getdate(payload.get("tanggal")),
            "jenis": payload.get("jenis") or "Hama",
            "nama": payload.get("nama") or None,
            "tingkat_serangan": payload.get("tingkat_serangan") or "Ringan",
            "bagian_terserang": payload.get("bagian_terserang") or None,
            "catatan": payload.get("catatan") or None,
            "latitude": flt(payload.get("lat")) if payload.get("lat") is not None else None,
            "longitude": flt(payload.get("lon")) if payload.get("lon") is not None else None,
            "ai_label": payload.get("ai_label") or None,
            "ai_confidence": (
                flt(payload.get("ai_confidence"))
                if payload.get("ai_confidence") is not None
                else None
            ),
            "ai_recommendation": payload.get("ai_recommendation") or None,
            "ai_provider": payload.get("ai_provider") or None,
            "status": payload.get("status") or "Perlu Review",
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    return doc.name


def _sync_pest_log(payload, ctx, client_uuid):
    reasons = _validate_pest_log(payload, ctx)
    if reasons:
        return reasons, None
    return [], _create_pest_log(payload, client_uuid)


def _validate_agronomy(payload, ctx, date_field, require_planting=True):
    farm = cstr(payload.get("farm")).strip()
    if not farm or farm not in ctx.farm_names:
        return ["farm_not_owned"]
    if require_planting:
        planting = cstr(payload.get("planting_record")).strip()
        if not planting or not frappe.db.exists("Planting Record", planting):
            return ["missing_required_link"]
    if not payload.get(date_field):
        return ["missing_required_link"]
    return []


def _create_crop_observation(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Crop Observation",
            "client_uuid": client_uuid,
            "planting_record": cstr(payload.get("planting_record")).strip(),
            "observation_date": getdate(payload.get("observation_date")),
            "growth_stage": payload.get("growth_stage") or None,
            "plant_height_cm": flt(payload.get("plant_height_cm")),
            "leaf_count": int(flt(payload.get("leaf_count"))),
            "condition": payload.get("condition") or None,
            "notes": payload.get("notes") or None,
            "latitude": flt(payload.get("lat")) if payload.get("lat") is not None else None,
            "longitude": flt(payload.get("lon")) if payload.get("lon") is not None else None,
            "observed_by": frappe.session.user,
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.name


def _sync_crop_observation(payload, ctx, client_uuid):
    reasons = _validate_agronomy(payload, ctx, "observation_date")
    if reasons:
        return reasons, None
    return [], _create_crop_observation(payload, client_uuid)


def _create_soil_test(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Soil Test",
            "client_uuid": client_uuid,
            "farm": cstr(payload.get("farm")).strip(),
            "farm_plot": cstr(payload.get("farm_plot")).strip() or None,
            "planting_record": cstr(payload.get("planting_record")).strip() or None,
            "test_date": getdate(payload.get("test_date")),
            "sample_id": payload.get("sample_id") or None,
            "lab_name": payload.get("lab_name") or None,
            "ph": flt(payload.get("ph")),
            "nitrogen": flt(payload.get("nitrogen")),
            "phosphorus": flt(payload.get("phosphorus")),
            "potassium": flt(payload.get("potassium")),
            "organic_matter": flt(payload.get("organic_matter")),
            "cec": flt(payload.get("cec")),
            "moisture": flt(payload.get("moisture")),
            "texture": payload.get("texture") or None,
            "notes": payload.get("notes") or None,
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.name


def _sync_soil_test(payload, ctx, client_uuid):
    reasons = _validate_agronomy(payload, ctx, "test_date", require_planting=False)
    if reasons:
        return reasons, None
    return [], _create_soil_test(payload, client_uuid)


def _create_plant_health(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Plant Health Assessment",
            "client_uuid": client_uuid,
            "planting_record": cstr(payload.get("planting_record")).strip(),
            "assessment_date": getdate(payload.get("assessment_date")),
            "health_status": payload.get("health_status") or None,
            "health_score": int(flt(payload.get("health_score"))),
            "pest_present": 1 if payload.get("pest_present") else 0,
            "disease_present": 1 if payload.get("disease_present") else 0,
            "symptoms": payload.get("symptoms") or None,
            "notes": payload.get("notes") or None,
            "latitude": flt(payload.get("lat")) if payload.get("lat") is not None else None,
            "longitude": flt(payload.get("lon")) if payload.get("lon") is not None else None,
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.name


def _sync_plant_health(payload, ctx, client_uuid):
    reasons = _validate_agronomy(payload, ctx, "assessment_date")
    if reasons:
        return reasons, None
    return [], _create_plant_health(payload, client_uuid)


# Registry doctype -> handler(payload, ctx, client_uuid) -> (reasons, created_name).
def _validate_post_harvest_batch(payload, ctx):
    harvest = cstr(payload.get("harvest_record")).strip()
    if not harvest or not frappe.db.exists("Harvest Record", harvest):
        return ["missing_required_link"]
    farm = frappe.db.get_value("Harvest Record", harvest, "farm")
    if not farm or farm not in ctx.farm_names:
        return ["farm_not_owned"]
    qty = flt(payload.get("quantity")) or flt(
        frappe.db.get_value("Harvest Record", harvest, "total_net_weight")
    )
    if qty <= 0:
        return ["invalid_quantity"]
    return []


def _create_post_harvest_batch(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Post Harvest Batch",
            "client_uuid": client_uuid,
            "harvest_record": cstr(payload.get("harvest_record")).strip(),
            "batch_date": getdate(payload["batch_date"]) if payload.get("batch_date") else None,
            "quantity": flt(payload.get("quantity")),
            "unit": payload.get("unit") or "Kg",
            "grade": payload.get("grade") or None,
            "storage_location": payload.get("storage_location") or None,
            "status": payload.get("status") or "Draft",
            "notes": payload.get("notes") or None,
            "attachment": payload.get("attachment") or None,
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    return doc.name


def _sync_post_harvest_batch(payload, ctx, client_uuid):
    reasons = _validate_post_harvest_batch(payload, ctx)
    if reasons:
        return reasons, None
    return [], _create_post_harvest_batch(payload, client_uuid)


def _batch_in_scope(batch, ctx):
    if not batch or not frappe.db.exists("Post Harvest Batch", batch):
        return False
    farm = frappe.db.get_value("Post Harvest Batch", batch, "farm")
    return not farm or farm in ctx.farm_names


def _validate_harvest_quality(payload, ctx):
    if not _batch_in_scope(cstr(payload.get("post_harvest_batch")).strip(), ctx):
        return ["missing_required_link"]
    if payload.get("inspection_date"):
        try:
            getdate(payload["inspection_date"])
        except (TypeError, ValueError):
            return ["invalid_inspection_date"]
    return []


def _create_harvest_quality(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Harvest Quality Inspection",
            "client_uuid": client_uuid,
            "post_harvest_batch": cstr(payload.get("post_harvest_batch")).strip(),
            "inspection_date": getdate(payload["inspection_date"]) if payload.get("inspection_date") else None,
            "grade": payload.get("grade") or None,
            "result": payload.get("result") or None,
            "moisture": flt(payload.get("moisture")),
            "defects": flt(payload.get("defects")),
            "foreign_matter": flt(payload.get("foreign_matter")),
            "quality_score": flt(payload.get("quality_score")),
            "appearance": payload.get("appearance") or None,
            "notes": payload.get("notes") or None,
            "attachment": payload.get("attachment") or None,
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    return doc.name


def _sync_harvest_quality(payload, ctx, client_uuid):
    reasons = _validate_harvest_quality(payload, ctx)
    if reasons:
        return reasons, None
    return [], _create_harvest_quality(payload, client_uuid)


def _packaging_items(payload):
    rows = []
    for row in payload.get("items") or []:
        rows.append(
            {
                "package_type": cstr(row.get("package_type")).strip(),
                "grade": row.get("grade") or None,
                "units": int(flt(row.get("units"))),
                "qty_per_unit": flt(row.get("qty_per_unit")),
                "unit": row.get("unit") or "Kg",
                "label_code": row.get("label_code") or None,
            }
        )
    return rows


def _validate_packaging(payload, ctx):
    if not _batch_in_scope(cstr(payload.get("post_harvest_batch")).strip(), ctx):
        return ["missing_required_link"]
    if not payload.get("items"):
        return ["missing_items"]
    return []


def _create_packaging(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Packaging Record",
            "client_uuid": client_uuid,
            "post_harvest_batch": cstr(payload.get("post_harvest_batch")).strip(),
            "packaging_date": getdate(payload["packaging_date"]) if payload.get("packaging_date") else None,
            "status": payload.get("status") or "Draft",
            "items": _packaging_items(payload),
            "notes": payload.get("notes") or None,
            "attachment": payload.get("attachment") or None,
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    return doc.name


def _sync_packaging(payload, ctx, client_uuid):
    reasons = _validate_packaging(payload, ctx)
    if reasons:
        return reasons, None
    return [], _create_packaging(payload, client_uuid)


def _validate_storage_movement(payload, ctx):
    if not _batch_in_scope(cstr(payload.get("post_harvest_batch")).strip(), ctx):
        return ["missing_required_link"]
    if cstr(payload.get("direction")).strip() not in ("In", "Out", "Transfer"):
        return ["invalid_direction"]
    if flt(payload.get("quantity")) <= 0:
        return ["invalid_quantity"]
    return []


def _create_storage_movement(payload, client_uuid):
    doc = frappe.get_doc(
        {
            "doctype": "Storage Movement",
            "client_uuid": client_uuid,
            "movement_date": getdate(payload["movement_date"]) if payload.get("movement_date") else None,
            "direction": cstr(payload.get("direction")).strip(),
            "post_harvest_batch": cstr(payload.get("post_harvest_batch")).strip(),
            "from_location": payload.get("from_location") or None,
            "to_location": payload.get("to_location") or None,
            "quantity": flt(payload.get("quantity")),
            "unit": payload.get("unit") or "Kg",
            "reference": payload.get("reference") or None,
            "notes": payload.get("notes") or None,
        }
    )
    doc.insert(ignore_permissions=True)
    doc.add_comment("Info", f"Disinkron dari perangkat {cstr(payload.get('device_id'))}")
    return doc.name


def _sync_storage_movement(payload, ctx, client_uuid):
    reasons = _validate_storage_movement(payload, ctx)
    if reasons:
        return reasons, None
    return [], _create_storage_movement(payload, client_uuid)


_SYNC_HANDLERS = {
    "Plant Geotag": _apply_plant_geotag,
    "Farm Activity": _sync_farm_activity,
    "Harvest Record": _sync_harvest_record,
    "Pest and Disease Log": _sync_pest_log,
    "Farm Expense": _sync_farm_expense,
    "Crop Observation": _sync_crop_observation,
    "Soil Test": _sync_soil_test,
    "Plant Health Assessment": _sync_plant_health,
    "Post Harvest Batch": _sync_post_harvest_batch,
    "Harvest Quality Inspection": _sync_harvest_quality,
    "Packaging Record": _sync_packaging,
    "Storage Movement": _sync_storage_movement,
}


AUTO_PRUNE_SECONDS = 24 * 3600
MAX_PHOTO_CHUNKS = 2000


@frappe.whitelist()
def upload_photo():
    """Terima satu chunk foto multipart; rakit & lampirkan saat semua chunk tiba."""
    field_officer = _mobile.resolve_field_officer()
    device = _mobile.resolve_device_for_user(field_officer["user"])
    if not device or device["status"] != "approved":
        return {
            "received_chunks": 0,
            "total_chunks": 0,
            "complete": False,
            "reason": "device_not_approved",
        }

    form = frappe.local.form_dict or {}
    client_uuid = cstr(form.get("client_uuid")).strip()
    if not _mobile.valid_client_uuid(client_uuid):
        return {
            "received_chunks": 0,
            "total_chunks": 0,
            "complete": False,
            "reason": "invalid_client_uuid",
        }
    try:
        chunk_index = int(form.get("chunk_index"))
        total_chunks = int(form.get("total_chunks"))
    except (TypeError, ValueError):
        frappe.throw("chunk_index dan total_chunks wajib berupa angka.", frappe.ValidationError)
    if not client_uuid:
        frappe.throw("client_uuid wajib diisi.", frappe.ValidationError)

    uploaded = frappe.request.files.get("data") if frappe.request else None
    if uploaded is None:
        frappe.throw("File chunk 'data' wajib diunggah.", frappe.ValidationError)
    data = uploaded.read()

    owner = frappe.db.get_value("Plant Geotag", {"client_uuid": client_uuid}, "name")
    if not owner:
        reasons = _mobile.rejected_reasons(client_uuid)
        if reasons:
            _mobile.remove_chunk_dir(client_uuid)
            return {
                "received_chunks": 0,
                "total_chunks": total_chunks,
                "complete": False,
                "reason": "metadata_rejected",
            }
        return {
            "received_chunks": 0,
            "total_chunks": total_chunks,
            "complete": False,
            "reason": "metadata_pending",
        }
    if frappe.db.get_value("Plant Geotag", owner, "owner") != frappe.session.user:
        frappe.throw("Foto bukan milik pengguna ini.", frappe.PermissionError)

    progress = _store_chunk(client_uuid, chunk_index, total_chunks, data)
    if not progress["complete"]:
        return {**progress, "complete": False, "sha256_ok": None}

    return _finalize_photo(client_uuid)


def _store_chunk(client_uuid, chunk_index, total_chunks, data):
    if total_chunks < 1 or total_chunks > MAX_PHOTO_CHUNKS:
        frappe.throw("total_chunks di luar batas wajar.", frappe.ValidationError)
    if chunk_index < 0 or chunk_index >= total_chunks:
        frappe.throw("chunk_index di luar rentang.", frappe.ValidationError)

    # Chunk yang menganggur > 24 jam dimulai ulang: tidak ada penyapu latar.
    path = _mobile.chunk_dir(client_uuid)
    if os.path.isdir(path) and time.time() - os.path.getmtime(path) > AUTO_PRUNE_SECONDS:
        _mobile.remove_chunk_dir(client_uuid)

    path = _mobile.ensure_chunk_dir(client_uuid)
    total_file = os.path.join(path, "total.txt")
    if os.path.exists(total_file):
        with open(total_file, encoding="utf-8") as handle:
            stored_total = int(handle.read().strip() or 0)
        if stored_total != total_chunks:
            _mobile.remove_chunk_dir(client_uuid)
            path = _mobile.ensure_chunk_dir(client_uuid)

    with open(total_file, "w", encoding="utf-8") as handle:
        handle.write(str(total_chunks))
    with open(os.path.join(path, f"{chunk_index:05d}.part"), "wb") as handle:
        handle.write(data)

    received = len([name for name in os.listdir(path) if name.endswith(".part")])
    return {"received_chunks": received, "total_chunks": total_chunks, "complete": received >= total_chunks}


def _finalize_photo(client_uuid):
    path = _mobile.chunk_dir(client_uuid)
    names = sorted(name for name in os.listdir(path) if name.endswith(".part"))
    with open(os.path.join(path, "total.txt"), encoding="utf-8") as handle:
        total_chunks = int(handle.read().strip() or 0)

    parts = []
    for name in names:
        with open(os.path.join(path, name), "rb") as handle:
            parts.append(handle.read())
    content = b"".join(parts)
    plant_name = frappe.db.get_value("Plant Geotag", {"client_uuid": client_uuid}, "name")
    row = frappe.db.get_value(
        "Foto Tanaman",
        {"parent": plant_name, "parenttype": "Plant Geotag", "client_uuid": client_uuid},
        ["name", "sha256"],
        as_dict=True,
    )
    expected = cstr(row.sha256 if row else "").strip().lower()
    actual = hashlib.sha256(content).hexdigest()

    if not expected or actual != expected:
        _mobile.remove_chunk_dir(client_uuid)
        return {
            "received_chunks": len(names),
            "total_chunks": total_chunks,
            "complete": False,
            "sha256_ok": False,
            "reason": "sha256_mismatch",
        }

    plant = frappe.get_doc("Plant Geotag", plant_name)
    child = next(item for item in plant.foto if item.client_uuid == client_uuid)
    if child.foto:
        _mobile.remove_chunk_dir(client_uuid)
        return {
            "received_chunks": len(names),
            "total_chunks": total_chunks,
            "complete": True,
            "sha256_ok": True,
        }

    # File.before_insert melakukan strip EXIF untuk berkas image/jpeg; pakai
    # .jpg hanya bila benar-benar JPEG agar payload uji/bukan gambar tidak gagal.
    suffix = ".jpg" if content.startswith(b"\xff\xd8\xff") else ".bin"
    file_doc = frappe.get_doc(
        {
            "doctype": "File",
            "file_name": f"{client_uuid}{suffix}",
            "is_private": 1,
            "content": content,
            "attached_to_doctype": "Plant Geotag",
            "attached_to_name": plant_name,
        }
    ).insert(ignore_permissions=True)

    child.foto = file_doc.file_url
    plant.save(ignore_permissions=True)
    _mobile.clear_rejected(client_uuid)
    _mobile.remove_chunk_dir(client_uuid)

    return {
        "received_chunks": len(names),
        "total_chunks": total_chunks,
        "complete": True,
        "sha256_ok": True,
    }


ATTACHMENT_FIELDS = {
    "Pest and Disease Log": "foto",
    "Farm Activity": "attachment",
    "Harvest Record": "attachment",
    "Crop Observation": "photo",
    "Plant Health Assessment": "photo",
    "Soil Test": "attachment",
    "Post Harvest Batch": "attachment",
    "Harvest Quality Inspection": "attachment",
    "Packaging Record": "attachment",
    "Farm Expense": "receipt",
}


@frappe.whitelist()
def upload_attachment():
    """Terima chunk lampiran untuk kegiatan/panen/laporan hama (generic)."""
    field_user = _mobile.resolve_field_user()
    form = frappe.local.form_dict or {}
    doctype = cstr(form.get("doctype")).strip()
    client_uuid = cstr(form.get("client_uuid")).strip()
    if doctype not in ATTACHMENT_FIELDS:
        return {"complete": False, "reason": "unsupported_doctype"}
    if not _mobile.valid_client_uuid(client_uuid):
        return {"complete": False, "reason": "invalid_client_uuid"}
    try:
        chunk_index = int(form.get("chunk_index"))
        total_chunks = int(form.get("total_chunks"))
    except (TypeError, ValueError):
        frappe.throw("chunk_index dan total_chunks wajib berupa angka.", frappe.ValidationError)

    uploaded = frappe.request.files.get("data") if frappe.request else None
    if uploaded is None:
        frappe.throw("File chunk 'data' wajib diunggah.", frappe.ValidationError)
    data = uploaded.read()

    owner = frappe.db.get_value(doctype, {"client_uuid": client_uuid}, "name")
    if not owner:
        return {
            "received_chunks": 0,
            "total_chunks": total_chunks,
            "complete": False,
            "reason": "metadata_pending",
        }
    if frappe.db.get_value(doctype, owner, "owner") != frappe.session.user:
        frappe.throw("Lampiran bukan milik pengguna ini.", frappe.PermissionError)

    progress = _store_chunk(client_uuid, chunk_index, total_chunks, data)
    if not progress["complete"]:
        return {**progress, "complete": False}
    return _finalize_attachment(doctype, owner, client_uuid)


def _finalize_attachment(doctype, owner, client_uuid):
    path = _mobile.chunk_dir(client_uuid)
    names = sorted(name for name in os.listdir(path) if name.endswith(".part"))
    parts = []
    for name in names:
        with open(os.path.join(path, name), "rb") as handle:
            parts.append(handle.read())
    content = b"".join(parts)
    if not content:
        _mobile.remove_chunk_dir(client_uuid)
        return {
            "received_chunks": len(names),
            "total_chunks": len(names),
            "complete": False,
            "reason": "empty_file",
        }
    suffix = ".jpg" if content.startswith(b"\xff\xd8\xff") else ".bin"
    field = ATTACHMENT_FIELDS[doctype]

    doc = frappe.get_doc(doctype, owner)
    if doc.get(field):
        _mobile.remove_chunk_dir(client_uuid)
        return {"received_chunks": len(names), "total_chunks": len(names), "complete": True}

    file_doc = frappe.get_doc(
        {
            "doctype": "File",
            "file_name": f"{client_uuid}{suffix}",
            "is_private": 1,
            "content": content,
            "attached_to_doctype": doctype,
            "attached_to_name": owner,
        }
    ).insert(ignore_permissions=True)

    doc.set(field, file_doc.file_url)
    doc.save(ignore_permissions=True)
    _mobile.clear_rejected(client_uuid)
    _mobile.remove_chunk_dir(client_uuid)
    return {"received_chunks": len(names), "total_chunks": len(names), "complete": True}


EVIDENCE_DOCTYPES = {"Farm Activity", "Harvest Record"}


def _evidence_key(doctype, name):
    """Stable chunk-directory key for an existing record (no client_uuid)."""
    return hashlib.sha1(f"{doctype}:{name}".encode("utf-8")).hexdigest()


@frappe.whitelist()
def get_evidence_targets():
    """Daftar record yang bisa dilampiri bukti foto oleh user lapangan."""
    field_user = _mobile.resolve_field_user()
    farm_names = list(_mobile.field_farm_names(field_user))
    if not farm_names:
        return {"activities": [], "harvests": []}

    activities = frappe.get_all(
        "Farm Activity",
        filters={"farm": ["in", farm_names]},
        fields=["name", "farm", "farm_plot", "activity_type", "activity_date", "status", "attachment"],
        order_by="activity_date desc, creation desc",
        limit_page_length=200,
        ignore_permissions=True,
    )
    harvests = frappe.get_all(
        "Harvest Record",
        filters={"farm": ["in", farm_names]},
        fields=["name", "farm", "farm_plot", "crop", "harvest_date", "status", "attachment"],
        order_by="harvest_date desc, creation desc",
        limit_page_length=200,
        ignore_permissions=True,
    )

    plot_ids = {
        row.get("farm_plot")
        for row in list(activities) + list(harvests)
        if row.get("farm_plot")
    }
    plot_names = {}
    if plot_ids:
        for plot in frappe.get_all(
            "Farm Plot",
            filters={"name": ["in", list(plot_ids)]},
            fields=["name", "plot_name", "plot_code"],
            ignore_permissions=True,
        ):
            plot_names[plot["name"]] = cstr(plot["plot_code"] or plot["plot_name"])

    def decorate(rows, doctype, date_field, extra_field):
        return [
            {
                "doctype": doctype,
                "name": row["name"],
                "farm": row["farm"],
                "farm_plot": row.get("farm_plot"),
                "plot_name": plot_names.get(row.get("farm_plot"), cstr(row.get("farm_plot"))),
                extra_field: cstr(row.get(extra_field)),
                "date": cstr(row.get(date_field)),
                "status": cstr(row.get("status")),
                "has_attachment": bool(row.get("attachment")),
                "attachment": cstr(row.get("attachment")),
            }
            for row in rows
        ]

    return {
        "activities": decorate(activities, "Farm Activity", "activity_date", "activity_type"),
        "harvests": decorate(harvests, "Harvest Record", "harvest_date", "crop"),
    }


@frappe.whitelist()
def upload_evidence():
    """Lampirkan satu foto bukti ke record yang sudah ada (by name)."""
    field_user = _mobile.resolve_field_user()
    farm_names = set(_mobile.field_farm_names(field_user))

    form = frappe.local.form_dict or {}
    doctype = cstr(form.get("doctype")).strip()
    name = cstr(form.get("name")).strip()
    if doctype not in EVIDENCE_DOCTYPES:
        return {"complete": False, "reason": "unsupported_doctype"}
    if not name or not frappe.db.exists(doctype, name):
        return {"complete": False, "reason": "record_not_found"}
    if frappe.db.get_value(doctype, name, "farm") not in farm_names:
        frappe.throw("Record ini bukan milik farm Anda.", frappe.PermissionError)

    try:
        chunk_index = int(form.get("chunk_index"))
        total_chunks = int(form.get("total_chunks"))
    except (TypeError, ValueError):
        frappe.throw("chunk_index dan total_chunks wajib berupa angka.", frappe.ValidationError)

    uploaded = frappe.request.files.get("data") if frappe.request else None
    if uploaded is None:
        frappe.throw("File chunk 'data' wajib diunggah.", frappe.ValidationError)
    data = uploaded.read()

    key = _evidence_key(doctype, name)
    progress = _store_chunk(key, chunk_index, total_chunks, data)
    if not progress["complete"]:
        return {**progress, "complete": False}
    return _finalize_evidence(doctype, name, key)


def _finalize_evidence(doctype, name, key):
    path = _mobile.chunk_dir(key)
    names = sorted(entry for entry in os.listdir(path) if entry.endswith(".part"))
    parts = []
    for entry in names:
        with open(os.path.join(path, entry), "rb") as handle:
            parts.append(handle.read())
    content = b"".join(parts)
    if not content:
        _mobile.remove_chunk_dir(key)
        return {
            "received_chunks": len(names),
            "total_chunks": len(names),
            "complete": False,
            "reason": "empty_file",
        }
    suffix = ".jpg" if content.startswith(b"\xff\xd8\xff") else ".bin"

    file_doc = frappe.get_doc(
        {
            "doctype": "File",
            "file_name": f"{key}{suffix}",
            "is_private": 1,
            "content": content,
            "attached_to_doctype": doctype,
            "attached_to_name": name,
        }
    ).insert(ignore_permissions=True)
    frappe.db.set_value(doctype, name, "attachment", file_doc.file_url, update_modified=False)
    _mobile.remove_chunk_dir(key)
    return {"received_chunks": len(names), "total_chunks": len(names), "complete": True}
