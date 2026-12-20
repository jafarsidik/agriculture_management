"""Helper bersama endpoint mobile Geotag DAS (P1)."""

import os
import re
import shutil
from datetime import datetime, timezone

import frappe
from frappe.utils import add_days, cstr, getdate, now_datetime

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


def resolve_field_officer(user=None):
    user = user or frappe.session.user
    row = frappe.db.get_value(
        "AG Field Officer", {"user": user}, ["name", "nama", "user"], as_dict=True
    )
    if not row:
        frappe.throw(
            "Akun ini belum terhubung ke AG Field Officer.", frappe.PermissionError
        )
    return row


def resolve_device_for_user(user):
    """Perangkat aktif user: utamakan is_primary, lalu device approved milik user."""
    if not user:
        return None
    primary = frappe.db.get_value(
        "Device",
        {"user": user, "status": "approved", "is_primary": 1},
        ["name", "device_id", "status", "user", "field_officer"],
        as_dict=True,
    )
    if primary:
        return primary
    return frappe.db.get_value(
        "Device",
        {"user": user, "status": "approved"},
        ["name", "device_id", "status", "user", "field_officer"],
        as_dict=True,
    )


def device_reasons(field_officer, payload_device_id=None):
    user = field_officer.get("user") if isinstance(field_officer, dict) else cstr(field_officer)
    device = None
    if payload_device_id:
        device = frappe.db.get_value(
            "Device",
            {"device_id": payload_device_id},
            ["name", "device_id", "status", "user", "field_officer"],
            as_dict=True,
        )
    if not device or device.get("user") != user or device["status"] != "approved":
        fallback = resolve_device_for_user(user)
        if fallback and fallback["status"] == "approved":
            device = fallback
    reasons = []
    if not device:
        reasons.append("device_not_approved")
        return None, reasons
    if device.get("user") and device["user"] != user:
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


def _assignment_rows(field_officer, active_only=True):
    """Baris penugasan pada AG Field Officer (child table)."""
    if not field_officer:
        return []
    doc = frappe.get_doc("AG Field Officer", field_officer)
    today = getdate()
    rows = []
    for row in doc.get("assignments") or []:
        if not row.farm:
            continue
        if active_only:
            if (row.status or "Aktif") != "Aktif":
                continue
            if row.start_date and getdate(row.start_date) > today:
                continue
            if row.end_date and getdate(row.end_date) < today:
                continue
        rows.append(row)
    return rows


def active_farm_names(field_officer):
    return list({row.farm for row in _assignment_rows(field_officer, active_only=True)})


def current_assignment(field_officer):
    rows = _assignment_rows(field_officer, active_only=True)
    if not rows:
        return None
    rows = sorted(rows, key=lambda row: (row.start_date or "", row.idx or 0), reverse=True)
    row = rows[0]
    return {
        "farm": row.farm,
        "wilayah": row.wilayah,
        "start_date": row.start_date,
        "end_date": row.end_date,
        "status": row.status,
    }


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


def resolve_field_user(user=None):
    """User lapangan: AG Field Officer (field officer) yang terhubung ke User."""
    user = user or frappe.session.user
    field_officer = frappe.db.get_value(
        "AG Field Officer", {"user": user}, ["name", "nama", "user"], as_dict=True
    )
    if field_officer:
        field_officer["kind"] = "field_officer"
        return field_officer
    frappe.throw(
        "Akun ini belum terhubung ke AG Field Officer (field officer).", frappe.PermissionError
    )


def field_farm_names(field_user):
    """Farm yang berhak diakses user lapangan (dari penugasan field_officer)."""
    return active_farm_names(field_user["name"])
