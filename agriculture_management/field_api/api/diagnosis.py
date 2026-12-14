"""Diagnosa hama/penyakit dari foto (FASE 4).

Fitur ini **pluggable**: provider dipilih di **Agriculture Settings**
(`diagnosis_provider`), dengan endpoint + API key disimpan di server sehingga
kunci tidak pernah masuk ke APK. Bila belum diatur, endpoint mengembalikan
``{available: False}`` dan aplikasi menyembunyikan/menonaktifkan aksi diagnosa.

Kontrak endpoint: menerima JSON ``{"image_base64": "..."}`` dan mengembalikan
JSON dengan salah satu dari ``label``/``name``/``disease``, ``confidence``, dan
``recommendation``/``treatment``.
"""

import frappe
import requests
from frappe.utils import cstr, flt

REQUEST_TIMEOUT = 30


@frappe.whitelist()
def diagnose(image_base64, farm_plot=None):
    """Kirim foto gejala ke provider yang dikonfigurasi; kembalikan hasil ringkas."""
    settings = frappe.get_single("Agriculture Settings")
    provider = cstr(settings.get("diagnosis_provider") or "Nonaktif").strip()
    endpoint = cstr(settings.get("diagnosis_endpoint") or "").strip()
    if provider == "Nonaktif" or not endpoint:
        return {"available": False, "reason": "disabled"}
    if not image_base64:
        return {"available": False, "reason": "no_image"}

    api_key = None
    try:
        api_key = settings.get_password("diagnosis_api_key")
    except Exception:
        api_key = None
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    try:
        response = requests.post(
            endpoint,
            json={"image_base64": image_base64, "farm_plot": farm_plot},
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        raw = response.json()
    except Exception:
        frappe.log_error(frappe.get_traceback(), "field_api diagnosis error")
        return {"available": False, "reason": "provider_error"}

    return normalise(provider, raw)


def normalise(provider, raw):
    """Provider JSON -> {label, confidence, recommendation}."""
    payload = raw.get("data") if isinstance(raw.get("data"), dict) else raw
    label = (
        payload.get("label")
        or payload.get("name")
        or payload.get("disease")
        or payload.get("prediction")
        or ""
    )
    confidence = (
        payload.get("confidence")
        or payload.get("probability")
        or payload.get("score")
        or 0
    )
    recommendation = (
        payload.get("recommendation") or payload.get("treatment") or payload.get("advice") or ""
    )
    return {
        "available": True,
        "provider": provider,
        "label": cstr(label),
        "confidence": flt(confidence),
        "recommendation": cstr(recommendation),
    }