"""Endpoint peta publik (tautan `Share WebGIS`).

Publik hanya boleh membaca konfigurasi tautan dan fitur yang tercantum pada
`layer_aktif`. Tidak ada data sensitif (pemilik, catatan) yang diekspos dan
token yang tidak aktif/kedaluwarsa ditolak.
"""

import json

import frappe
from frappe.utils import cstr, getdate, today

from . import gis
from ._utils import valid_bbox

VALID_LAYERS = ("blok", "petak", "tanaman", "waypoint")
PUBLIC_FIELDS = {
    "blok": ["name", "kode", "sk_rehab_das", "luasan_ha", "status", "boundary", "bbox"],
    "petak": ["name", "kode", "blok", "jenis_tanaman", "luasan_ha", "jumlah_tanaman", "boundary", "bbox"],
    "tanaman": [
        "name",
        "kode",
        "sk_rehab_das",
        "petak",
        "blok",
        "jenis_tanaman",
        "kondisi",
        "status_validasi",
        "longitude",
        "latitude",
    ],
    "waypoint": ["name", "kode", "nama", "tipe", "longitude", "latitude"],
}
PUBLIC_MAX_FEATURES = 5000


def _parse_json(value):
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple, dict)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return None


def _share_doc(token):
    if not token:
        frappe.throw("Token tautan wajib diisi.", frappe.ValidationError)

    records = frappe.get_all(
        "Share WebGIS",
        filters={"token": cstr(token)},
        fields=["name", "token", "judul", "layer_aktif", "bbox", "aktif", "kedaluwarsa"],
        limit=1,
        ignore_permissions=True,
    )
    if not records:
        frappe.throw("Tautan tidak ditemukan.", frappe.DoesNotExistError)
    return records[0]


def _is_active(doc):
    if not doc.get("aktif"):
        return False
    expires = doc.get("kedaluwarsa")
    if not expires:
        return True
    try:
        return getdate(expires) >= getdate(today())
    except Exception:
        return False


def _allowed_layers(doc):
    layers = _parse_json(doc.get("layer_aktif"))
    if not isinstance(layers, (list, tuple)):
        return ["blok"]
    allowed = [layer for layer in layers if layer in VALID_LAYERS]
    return allowed or ["blok"]


@frappe.whitelist(allow_guest=True)
def get_public_view(token):
    """Konfigurasi tampilan publik. Guest boleh membaca bila token valid."""
    doc = _share_doc(token)
    return {
        "token": doc.token,
        "judul": doc.judul,
        "layer_aktif": _parse_json(doc.layer_aktif) or [],
        "bbox": _parse_json(doc.bbox),
        "aktif": 1 if doc.aktif else 0,
        "kedaluwarsa": cstr(doc.kedaluwarsa) or None,
    }


@frappe.whitelist(allow_guest=True)
def get_public_features(token, layer="blok", bbox=None, zoom=12, limit=None):
    """GeoJSON publik untuk satu layer yang diizinkan tautan.

    Bbox/zoom/limit divalidasi dan jumlah fitur dibatasi agar guest tidak dapat
    menarik seluruh tabel.
    """
    doc = _share_doc(token)
    if not _is_active(doc):
        frappe.throw("Tautan sudah tidak aktif.", frappe.PermissionError)
    if layer not in VALID_LAYERS:
        frappe.throw(f"Layer peta tidak dikenal: {layer}", frappe.ValidationError)
    if layer not in _allowed_layers(doc):
        frappe.throw("Layer tidak dibagikan pada tautan ini.", frappe.PermissionError)

    box = None
    if bbox not in (None, "", []):
        box = valid_bbox(bbox)
        if box is None:
            frappe.throw(
                "BBox tidak valid; gunakan [barat, selatan, timur, utara] pada EPSG:4326.",
                frappe.ValidationError,
            )
    try:
        requested = int(float(limit)) if limit else PUBLIC_MAX_FEATURES
    except (TypeError, ValueError):
        requested = PUBLIC_MAX_FEATURES
    feature_limit = max(1, min(requested, PUBLIC_MAX_FEATURES))

    return gis.collect_features(
        layer,
        box=box,
        zoom_value=float(zoom or 12),
        filters=None,
        limit_value=feature_limit,
        fields=PUBLIC_FIELDS[layer],
        ignore_permissions=True,
    )