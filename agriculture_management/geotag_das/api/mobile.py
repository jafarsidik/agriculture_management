"""Endpoint sinkronisasi aplikasi lapangan Geotag DAS.

Publik lewat ``override_whitelisted_methods``: ``geotag_das.api.mobile.*`` dan
``geotag_das.api.auth.login_device``.
"""

import hashlib
import json
import os
import time

import frappe
from frappe.auth import get_login_attempt_tracker
from frappe.utils import cstr, flt
from frappe.utils.password import check_password

from . import _mobile
from ._utils import haversine_m, parse_json, point_in_polygon


@frappe.whitelist(allow_guest=True, methods=["POST"])
def login_device(username, password, device_id, device_info=None):
    """Autentikasi surveyor + perangkat; terbitkan Bearer hanya bila device disetujui."""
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

    surveyor = _mobile.resolve_surveyor(user.name)

    device = frappe.db.get_value(
        "Device",
        {"device_id": device_id},
        ["name", "device_id", "status", "surveyor"],
        as_dict=True,
    )
    if device and device["surveyor"] != surveyor["name"]:
        frappe.throw("Perangkat ini terdaftar untuk surveyor lain.", frappe.PermissionError)
    if not device:
        info = ""
        if isinstance(device_info, dict):
            info = " · ".join(
                cstr(device_info.get(key)).strip()
                for key in ("manufacturer", "model", "os_version", "app_version")
                if cstr(device_info.get(key)).strip()
            )
        doc = frappe.get_doc(
            {
                "doctype": "Device",
                "device_id": device_id,
                "surveyor": surveyor["name"],
                "status": "pending",
                "info": info[:140],
            }
        ).insert(ignore_permissions=True)
        device = {"name": doc.name, "device_id": device_id, "status": "pending", "surveyor": surveyor["name"]}

    assignment = _mobile.current_assignment(surveyor["name"])
    company = province = kabupaten = ""
    if assignment:
        sk = frappe.db.get_value(
            "SK Rehab DAS",
            assignment["sk_rehab_das"],
            ["sk_ippkh", "provinsi", "kabupaten"],
            as_dict=True,
        )
        if sk:
            province = cstr(sk.provinsi)
            kabupaten = cstr(sk.kabupaten)
            if sk.sk_ippkh:
                company = cstr(
                    frappe.db.get_value("SK IPPKH", sk.sk_ippkh, "entitas") or ""
                )

    roles = frappe.get_roles(user.name)
    role = "Surveyor" if "Surveyor" in roles else next(
        (item for item in roles if item not in ("All", "Guest", "Desk User")), ""
    )

    token = ""
    if device["status"] == "approved":
        # Pastikan Surveyor.device_id terikat ke device yang dipakai login ini,
        # supaya get_bundle/upload_photo (yang resolve via Surveyor.device_id)
        # langsung mengenalinya.
        if surveyor.get("device_id") != device_id:
            frappe.db.set_value("Surveyor", surveyor["name"], "device_id", device_id)
            surveyor["device_id"] = device_id
        token = _mobile.issue_bearer_token(user.name)

    return {
        "token": token,
        "user": {
            "id": user.name,
            "name": surveyor["nama"],
            "full_name": user.full_name or surveyor["nama"],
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
    surveyor = _mobile.resolve_surveyor()
    device = _mobile.resolve_device_for_surveyor(surveyor)
    if not device or device["status"] != "approved":
        frappe.throw("Device surveyor belum disetujui.", frappe.PermissionError)

    assignment = _mobile.current_assignment(surveyor["name"])
    if not assignment:
        frappe.throw("Surveyor belum punya penugasan.", frappe.ValidationError)

    sk_name = assignment["sk_rehab_das"]
    sk = frappe.db.get_value(
        "SK Rehab DAS",
        sk_name,
        ["nomor_sk", "sk_ippkh", "provinsi", "kabupaten"],
        as_dict=True,
    )
    company = ""
    if sk and sk.sk_ippkh:
        company = cstr(frappe.db.get_value("SK IPPKH", sk.sk_ippkh, "entitas") or "")

    blocks = frappe.get_all(
        "Blok",
        filters={"sk_rehab_das": sk_name},
        fields=["name", "kode", "boundary", "bbox"],
        order_by="name asc",
        ignore_permissions=True,
    )
    petaks = []
    if blocks:
        petaks = frappe.get_all(
            "Petak",
            filters={"blok": ["in", [row["name"] for row in blocks]]},
            fields=["name", "kode", "blok", "jumlah_tanaman", "boundary"],
            order_by="name asc",
            ignore_permissions=True,
        )

    planted_by_petak = {
        row["petak"]: row["total"]
        for row in frappe.db.sql(
            """
            SELECT petak, COUNT(*) AS total
            FROM `tabTanaman`
            WHERE sk_rehab_das = %s AND IFNULL(status_validasi, '') != 'Ditolak' AND IFNULL(petak, '') != ''
            GROUP BY petak
            """,
            (sk_name,),
            as_dict=True,
        )
    }

    petaks_by_block = {}
    for petak in petaks:
        planted = int(planted_by_petak.get(petak["name"], 0))
        boundary, boundary_error = _bundle_boundary(petak["boundary"])
        petaks_by_block.setdefault(petak["blok"], []).append(
            {
                "id": petak["name"],
                "block_id": petak["blok"],
                "name": cstr(petak["kode"]),
                "boundary": boundary,
                "boundary_error": boundary_error,
                "target": int(petak["jumlah_tanaman"] or 0),
                "planted": planted,
            }
        )

    blocks_payload = []
    for block in blocks:
        boundary, boundary_error = _bundle_boundary(block["boundary"])
        blocks_payload.append(
            {
                "id": block["name"],
                "name": cstr(block["kode"]),
                "boundary": boundary,
                "boundary_error": boundary_error,
                "petaks": petaks_by_block.get(block["name"], []),
            }
        )

    plants = frappe.get_all(
        "Tanaman",
        filters={"sk_rehab_das": sk_name, "status_validasi": ["!=", "Ditolak"]},
        fields=["name", "petak", "jenis_tanaman", "longitude", "latitude", "kondisi"],
        order_by="modified desc",
        limit_page_length=_mobile.MAX_BUNDLE_PLANTS,
        ignore_permissions=True,
    )

    plant_types = frappe.get_all(
        "Jenis Tanaman",
        fields=["name", "nama", "max_distance_m"],
        order_by="nama asc",
        ignore_permissions=True,
    )

    target_total = sum(int(petak["jumlah_tanaman"] or 0) for petak in petaks)
    planted_total = sum(int(planted_by_petak.get(petak["name"], 0)) for petak in petaks)

    bundle = {
        "assignment": {
            "sk_rehab_das": sk_name,
            "company": company,
            "province": cstr(sk.provinsi) if sk else "",
            "kabupaten": cstr(sk.kabupaten) if sk else "",
            "logo_url": cstr(frappe.conf.get("geotag_das_logo_url") or ""),
            "logo_sha256": cstr(frappe.conf.get("geotag_das_logo_sha256") or ""),
        },
        "blocks": blocks_payload,
        "plant_types": [
            {
                "id": row["name"],
                "name": row["nama"],
                "max_distance_m": flt(row["max_distance_m"] or 3),
            }
            for row in plant_types
        ],
        "existing_plants": [
            {
                "id": row["name"],
                "petak_id": cstr(row["petak"]),
                "plant_type_id": cstr(row["jenis_tanaman"]),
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
            "by_petak": [
                {
                    "petak_id": petak["name"],
                    "target": int(petak["jumlah_tanaman"] or 0),
                    "planted": int(planted_by_petak.get(petak["name"], 0)),
                }
                for petak in petaks
            ],
        },
        "validation_settings": _mobile.validation_settings(),
        "server_time": _mobile.now_iso(),
    }
    bundle["bundle_version"] = _bundle_version(sk_name, blocks, petaks, plants)
    return bundle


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


def _bundle_version(sk_name, blocks, petaks, plants):
    payload = json.dumps(
        {
            "sk": sk_name,
            "blocks": [row["name"] for row in blocks],
            "petaks": [row["name"] for row in petaks],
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

    surveyor = _mobile.resolve_surveyor()
    sk_names = set(_mobile.active_sk_names(surveyor["name"]))
    settings = _mobile.validation_settings()

    results = []
    for item in items:
        # Savepoint per item: kegagalan di tengah materialisasi tidak boleh
        # meninggalkan Tanaman setengah jadi yang mengunci client_uuid.
        frappe.db.savepoint("sync_item")
        try:
            results.append(_sync_one(item, surveyor, sk_names, settings))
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


def _sync_one(item, surveyor, sk_names, settings):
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

    existing = frappe.db.get_value("Tanaman", {"client_uuid": client_uuid}, "name")
    if existing:
        _mobile.clear_rejected(client_uuid)
        return {
            "client_uuid": client_uuid,
            "server_name": existing,
            "status": "duplicate",
            "reasons": ["duplicate_client_uuid"],
        }

    if doctype != "Plant Geotag":
        _mobile.mark_rejected(client_uuid, ["unsupported_doctype"])
        return {"client_uuid": client_uuid, "status": "rejected", "reasons": ["unsupported_doctype"]}

    if not isinstance(payload, dict):
        _mobile.mark_rejected(client_uuid, ["invalid_payload"])
        return {"client_uuid": client_uuid, "status": "rejected", "reasons": ["invalid_payload"]}

    device, reasons = _mobile.device_reasons(surveyor, payload.get("device_id"))
    reasons.extend(_validate_payload(payload, surveyor, sk_names, settings, device))

    if reasons:
        _mobile.mark_rejected(client_uuid, reasons)
        return {"client_uuid": client_uuid, "status": "rejected", "reasons": reasons}

    name = _create_plant(payload, surveyor, client_uuid)
    _mobile.clear_rejected(client_uuid)
    return {"client_uuid": client_uuid, "server_name": name, "status": "accepted", "reasons": []}


def _validate_payload(payload, surveyor, sk_names, settings, device):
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

    petak_name = cstr(payload.get("petak_id")).strip()
    petak = frappe.db.get_value(
        "Petak", petak_name, ["name", "blok", "boundary", "jenis_tanaman"], as_dict=True
    )
    if not petak or petak.blok not in _blok_names_for_sk(sk_names):
        reasons.append("petak_not_found")
        return reasons

    boundary = _json_or_empty(petak.boundary)
    if boundary and not point_in_polygon(lon, lat, boundary):
        reasons.append("outside_petak")

    plant_type = cstr(payload.get("plant_type_id")).strip()
    if not plant_type or not frappe.db.exists("Jenis Tanaman", plant_type):
        reasons.append("plant_type_not_in_petak")
        return reasons

    max_distance = _max_distance_for(plant_type, settings)
    try:
        claimed = float(payload.get("distance_confirmed_m"))
    except (TypeError, ValueError):
        claimed = None
    if claimed is not None and claimed > max_distance:
        reasons.append("distance_exceeded")

    nearest = _nearest_plant_distance(petak.name, lon, lat)
    if nearest is not None and nearest > max_distance:
        reasons.append("too_far_from_existing_plant")

    return reasons


def _blok_names_for_sk(sk_names):
    if not sk_names:
        return set()
    return set(
        frappe.get_all("Blok", filters={"sk_rehab_das": ["in", list(sk_names)]}, pluck="name")
    )


def _max_distance_for(plant_type, settings):
    value = frappe.db.get_value("Jenis Tanaman", plant_type, "max_distance_m")
    try:
        return float(value)
    except (TypeError, ValueError):
        return 3.0


def _nearest_plant_distance(petak_name, lon, lat):
    rows = frappe.get_all(
        "Tanaman",
        filters={"petak": petak_name, "status_validasi": ["!=", "Ditolak"]},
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


def _create_plant(payload, surveyor, client_uuid):
    petak = frappe.db.get_value("Petak", payload["petak_id"], ["name", "blok"], as_dict=True)
    blok = frappe.db.get_value("Blok", petak.blok, ["name", "sk_rehab_das"], as_dict=True)

    doc = frappe.get_doc(
        {
            "doctype": "Tanaman",
            "kode": _mobile.next_tanaman_kode(petak.name),
            "sk_rehab_das": blok.sk_rehab_das,
            "petak": petak.name,
            "blok": blok.name,
            "jenis_tanaman": payload["plant_type_id"],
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


AUTO_PRUNE_SECONDS = 24 * 3600
MAX_PHOTO_CHUNKS = 2000


@frappe.whitelist()
def upload_photo():
    """Terima satu chunk foto multipart; rakit & lampirkan saat semua chunk tiba."""
    surveyor = _mobile.resolve_surveyor()
    device = _mobile.resolve_device_for_surveyor(surveyor)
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

    owner = frappe.db.get_value("Tanaman", {"client_uuid": client_uuid}, "name")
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
    if frappe.db.get_value("Tanaman", owner, "owner") != frappe.session.user:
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
    plant_name = frappe.db.get_value("Tanaman", {"client_uuid": client_uuid}, "name")
    row = frappe.db.get_value(
        "Foto Tanaman",
        {"parent": plant_name, "parenttype": "Tanaman", "client_uuid": client_uuid},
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

    plant = frappe.get_doc("Tanaman", plant_name)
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
            "attached_to_doctype": "Tanaman",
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
