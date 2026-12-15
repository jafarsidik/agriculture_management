"""GreenCore adapter.

GreenCore is also a Frappe app. Two modes on the Agriculture side:

- **Local** (default): GreenCore is on the same site -> create the target GreenCore
  DocType directly via the ORM. No API key, no HTTP (cheaper when co-installed).
- **Remote**: GreenCore on another site -> POST the mapped payload, authenticated with
  either ``X-API-KEY`` or Frappe token auth (``Authorization: token key:secret``).

GreenCore can also PULL from Agriculture via its own Data Source/Sync Job hitting
``agriculture_management.agriculture_integration.api.get_source_data`` (see docs).
"""

import frappe
from frappe.utils import quote

from ..mapping import apply_field_mapping, safe_get, safe_password


def _payload(config, doc):
    payload = dict(apply_field_mapping(config, doc))
    payload.setdefault("source_system", "Agriculture Management")
    payload.setdefault("source_doctype", doc.doctype)
    payload.setdefault("source_document", doc.name)
    return payload


def _endpoint(settings, config):
    base = (safe_get(settings, "greencore_base_url") or "").rstrip("/")
    if not base:
        frappe.throw("GreenCore Base URL belum diatur (Agriculture Settings) untuk mode Remote.")
    target = (config.get("target_api") or "").strip()
    if target:
        return base + target if target.startswith("/") else f"{base}/{target}"
    target_doctype = config.get("target_doctype")
    if target_doctype:
        return f"{base}/api/resource/{quote(target_doctype)}"
    frappe.throw("Set 'Target API' atau 'Target DocType' pada rule GreenCore.")


def _headers(settings, method):
    if method == "Token":
        key = safe_password(settings, "greencore_api_key")
        secret = safe_password(settings, "greencore_api_secret")
        return {"Authorization": f"token {key}:{secret}"} if key else {}
    key = safe_password(settings, "greencore_api_key")
    return {"X-API-KEY": key} if key else {}


def execute(config, source_doc, settings):
    """Create/push to GreenCore. Returns (target, reference)."""
    payload = _payload(config, source_doc)
    method = safe_get(settings, "greencore_auth_method") or "Local"
    if method == "Local":
        return _create_local(payload, config.get("target_doctype"))
    return _create_remote(config, payload, settings, method)


def _create_local(payload, target_doctype):
    if not target_doctype:
        frappe.throw("Set 'Target DocType' GreenCore untuk mode Local.")
    if not frappe.db.exists("DocType", target_doctype):
        frappe.throw(
            f"DocType '{target_doctype}' tidak ada di site ini (GreenCore belum terpasang?). "
            "Pakai mode Remote atau target yang benar."
        )
    doc = frappe.new_doc(target_doctype)
    for field, value in payload.items():
        if doc.meta.has_field(field):
            doc.set(field, value)
    doc.flags.ignore_permissions = True
    doc.insert()
    return target_doctype, doc.name


def _create_remote(config, payload, settings, method):
    import requests

    response = requests.post(
        _endpoint(settings, config),
        json=payload,
        headers=_headers(settings, method),
        timeout=safe_get(settings, "integration_timeout") or 30,
    )
    response.raise_for_status()
    data = {}
    try:
        data = response.json()
    except ValueError:
        data = {}
    message = data.get("message") if isinstance(data.get("message"), (dict, str)) else None
    if isinstance(message, dict):
        reference = message.get("name") or message.get("id")
    else:
        reference = data.get("name") or data.get("id") or message
    return (
        config.get("target_doctype") or config.get("target_api") or "GreenCore",
        reference or str(response.status_code),
    )


def test_connection(settings):
    """Return (ok, message). Local checks the app; Remote pings the base URL."""
    method = safe_get(settings, "greencore_auth_method") or "Local"
    if method == "Local":
        installed = frappe.get_installed_apps()
        if "greencore" in installed:
            return True, "Connected (Local)"
        return False, "GreenCore tidak terpasang di site ini."
    base = (safe_get(settings, "greencore_base_url") or "").rstrip("/")
    if not base:
        return False, "Base URL belum diatur."
    try:
        import requests

        response = requests.get(
            base + "/api/method/ping",
            headers=_headers(settings, method),
            timeout=safe_get(settings, "integration_timeout") or 30,
        )
        if response.status_code == 200:
            return True, "Connected"
        return False, f"Failed: HTTP {response.status_code}"
    except Exception as error:  # noqa: BLE001
        return False, f"Failed: {error}"