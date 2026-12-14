"""Helper bersama endpoint mobile Geotag DAS (P1)."""

import os
import re
import shutil
from datetime import datetime, timezone

import frappe
from frappe.utils import add_days, cstr, now_datetime

OAUTH_CLIENT_APP = "Geotag DAS Mobile"
TOKEN_TTL_DAYS = 30
MAX_BUNDLE_PLANTS = 5000

# UUID v4 dari aplikasi memakai hex + tanda hubung; karakter lain (khususnya
# '/' dan '.') tidak diterima supaya tidak bisa keluar dari direktori chunk.
CLIENT_UUID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def valid_client_uuid(value):
    return bool(CLIENT_UUID_RE.fullmatch(cstr(value).strip()))

DEVICE_STATUS_LABELS = {
    "approved": "Disetujui",
    "pending": "Pending",
    "rejected": "Ditolak",
    "blocked": "Diblokir",
}

DEFAULT_VALIDATION = {
    # Field feedback (#4): 10 m was too strict on real devices and the manual distance
    # checklist is dropped for now. Both stay overridable via
    # `frappe.conf.geotag_das_validation`.
    "max_accuracy_m": 25,
    "block_mock_location": True,
    "block_root": True,
    "block_emulator": True,
    "min_battery_pct": 15,
    "require_checklist_distance": False,
    "block_clock_drift": False,
    "max_clock_drift_minutes": 10,
}

REJECTED_KEY = "geotag:rejected:{client_uuid}"


def validation_settings():
    settings = dict(DEFAULT_VALIDATION)
    override = frappe.conf.get("geotag_das_validation")
    if isinstance(override, dict):
        for key in DEFAULT_VALIDATION:
            if key in override:
                settings[key] = override[key]
    return settings


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def to_frappe_datetime(value):
    if not value:
        return None
    text = cstr(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed.strftime("%Y-%m-%d %H:%M:%S")


def resolve_surveyor(user=None):
    user = user or frappe.session.user
    row = frappe.db.get_value(
        "Surveyor", {"user": user}, ["name", "nama", "user", "device_id"], as_dict=True
    )
    if not row:
        frappe.throw(
            "Akun ini belum terhubung ke Surveyor.", frappe.PermissionError
        )
    return row


def resolve_device_for_surveyor(surveyor):
    """Perangkat aktif surveyor: utamakan Surveyor.device_id, lalu fallback ke
    Device approved milik surveyor ini. Fallback menjaga kasus admin menyetujui
    Device tapi field device_id di Surveyor belum terikat."""
    if surveyor.get("device_id"):
        device = frappe.db.get_value(
            "Device",
            {"device_id": surveyor["device_id"]},
            ["name", "device_id", "status", "surveyor"],
            as_dict=True,
        )
        if device and device["surveyor"] == surveyor["name"]:
            if device["status"] == "approved":
                return device
            # Field terikat ke device non-approved; cek apakah ada approved lain.
            approved = frappe.db.get_value(
                "Device",
                {"surveyor": surveyor["name"], "status": "approved"},
                ["name", "device_id", "status", "surveyor"],
                as_dict=True,
            )
            return approved or device
        # Field terikat ke device milik orang lain - abaikan, cari milik sendiri.
    return frappe.db.get_value(
        "Device",
        {"surveyor": surveyor["name"], "status": "approved"},
        ["name", "device_id", "status", "surveyor"],
        as_dict=True,
    )


def device_reasons(surveyor, payload_device_id=None):
    device_id = payload_device_id or surveyor.get("device_id")
    device = None
    if device_id:
        device = frappe.db.get_value(
            "Device",
            {"device_id": device_id},
            ["name", "device_id", "status", "surveyor"],
            as_dict=True,
        )
    if not device or device["surveyor"] != surveyor["name"] or device["status"] != "approved":
        fallback = resolve_device_for_surveyor(surveyor)
        if fallback and fallback["status"] == "approved":
            device = fallback
    reasons = []
    if not device:
        reasons.append("device_not_approved")
        return None, reasons
    if device["surveyor"] != surveyor["name"]:
        reasons.append("device_mismatch")
    if device["status"] != "approved":
        reasons.append("device_not_approved")
    return device, reasons


def device_status_label(status):
    return DEVICE_STATUS_LABELS.get(status, cstr(status))


def issue_bearer_token(user):
    client = frappe.db.get_value("OAuth Client", {"app_name": OAUTH_CLIENT_APP}, "name")
    if not client:
        frappe.throw(
            f"OAuth Client {OAUTH_CLIENT_APP} belum dibuat; jalankan bench migrate.",
            frappe.ValidationError,
        )

    # Satu token aktif per pengguna + client: login ulang membatalkan token lama.
    for name in frappe.get_all(
        "OAuth Bearer Token",
        filters={"user": user, "client": client, "status": "Active"},
        pluck="name",
        ignore_permissions=True,
    ):
        frappe.db.set_value("OAuth Bearer Token", name, "status", "Revoked")

    token = frappe.generate_hash(length=40)
    frappe.get_doc(
        {
            "doctype": "OAuth Bearer Token",
            "client": client,
            "user": user,
            "scopes": "all",
            "access_token": token,
            "expiration_time": add_days(now_datetime(), TOKEN_TTL_DAYS),
            "expires_in": TOKEN_TTL_DAYS * 86400,
            "status": "Active",
        }
    ).insert(ignore_permissions=True)
    return token


def active_farm_names(surveyor):
    return frappe.get_all(
        "Penugasan",
        filters={"surveyor": surveyor, "status": "Berjalan"},
        pluck="farm",
    )


def current_assignment(surveyor):
    rows = frappe.get_all(
        "Penugasan",
        filters={"surveyor": surveyor, "status": "Berjalan"},
        fields=["farm", "wilayah", "periode", "creation"],
        order_by="creation desc",
        limit_page_length=1,
    )
    if rows:
        return rows[0]
    rows = frappe.get_all(
        "Penugasan",
        filters={"surveyor": surveyor},
        fields=["farm", "wilayah", "periode", "creation"],
        order_by="creation desc",
        limit_page_length=1,
    )
    return rows[0] if rows else None


def next_plant_kode(farm_plot):
    base = f"PG-{farm_plot}"
    for _attempt in range(5):
        candidate = f"{base}-{frappe.generate_hash(length=6).upper()}"
        if not frappe.db.exists("Plant Geotag", candidate):
            return candidate
    frappe.throw("Gagal membuat kode tanaman unik.", frappe.ValidationError)


def mark_rejected(client_uuid, reasons):
    frappe.cache.set_value(
        REJECTED_KEY.format(client_uuid=client_uuid), list(reasons or []), expires_in_sec=86400
    )


def rejected_reasons(client_uuid):
    return frappe.cache.get_value(REJECTED_KEY.format(client_uuid=client_uuid))


def clear_rejected(client_uuid):
    frappe.cache.delete_value(REJECTED_KEY.format(client_uuid=client_uuid))


def chunk_dir(client_uuid):
    """Direktori chunk, selalu terikat di bawah private/geotag_uploads."""
    base = os.path.realpath(frappe.get_site_path("private", "geotag_uploads"))
    target = os.path.realpath(os.path.join(base, cstr(client_uuid)))
    if os.path.commonpath([base, target]) != base or target == base:
        frappe.throw("client_uuid tidak valid untuk direktori unggahan.", frappe.ValidationError)
    return target


def ensure_chunk_dir(client_uuid):
    path = chunk_dir(client_uuid)
    os.makedirs(path, exist_ok=True)
    return path


def remove_chunk_dir(client_uuid):
    path = chunk_dir(client_uuid)
    if os.path.isdir(path):
        shutil.rmtree(path, ignore_errors=True)


def owned_farm_names(user=None):
    user = user or frappe.session.user
    return [
        row["name"]
        for row in frappe.get_all(
            "Farm", filters={"owner_user": user}, fields=["name"], ignore_permissions=True
        )
    ]


def is_petani(user=None):
    """Petani = user yang memiliki kebun, atau punya Role "Petani" (boleh tanpa kebun)."""
    user = user or frappe.session.user
    if owned_farm_names(user):
        return True
    return "Petani" in frappe.get_roles(user)


def resolve_field_user(user=None):
    """User lapangan: Surveyor bila terhubung, kalau tidak petani; selain itu ditolak."""
    user = user or frappe.session.user
    surveyor = frappe.db.get_value(
        "Surveyor", {"user": user}, ["name", "nama", "user", "device_id"], as_dict=True
    )
    if surveyor:
        surveyor["kind"] = "surveyor"
        return surveyor
    penyuluh = frappe.db.get_value(
        "Penyuluh", {"user": user}, ["name", "nama", "user"], as_dict=True
    )
    if penyuluh:
        penyuluh["kind"] = "penyuluh"
        return penyuluh
    if is_petani(user):
        full_name = frappe.db.get_value("User", user, "full_name") or user
        return frappe._dict(
            kind="petani", name=user, nama=full_name, user=user, device_id=None
        )
    frappe.throw("Akun ini belum terhubung ke Surveyor atau kebun.", frappe.PermissionError)


def field_farm_names(field_user):
    """Farm yang berhak diakses user lapangan: penugasan (surveyor) atau miliknya (petani)."""
    if field_user.get("kind") == "petani":
        return owned_farm_names(field_user["user"])
    return active_farm_names(field_user["name"])
