"""GreenCore adapter.

GreenCore owns Risk/Compliance/ESG. Agriculture pushes configured operational data to
a GreenCore endpoint (mode "push") using its API key. GreenCore can also pull via its
own Data Source / Data Sync Job against the read endpoints in `integration.api`.
"""

import frappe

from ..mapping import apply_field_mapping


def _endpoint(settings, config):
    base = (settings.greencore_base_url or "").rstrip("/")
    if not base:
        frappe.throw("GreenCore Base URL belum diatur (Agriculture Settings).")
    target = (config.target_api or "").strip()
    if not target:
        frappe.throw("Target API/Topic GreenCore belum diatur pada rule.")
    return base + target if target.startswith("/") else f"{base}/{target}"


def _headers(settings):
    key = settings.get_password("greencore_api_key")
    return {"X-API-KEY": key} if key else {}


def _payload(config, doc):
    payload = dict(apply_field_mapping(config, doc))
    payload.setdefault("source_system", "Agriculture Management")
    payload.setdefault("source_doctype", doc.doctype)
    payload.setdefault("source_document", doc.name)
    return payload


def execute(config, source_doc, settings):
    """POST the mapped payload to GreenCore. Returns (target, reference)."""
    import requests

    response = requests.post(
        _endpoint(settings, config),
        json=_payload(config, source_doc),
        headers=_headers(settings),
        timeout=settings.integration_timeout or 30,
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
    return (config.target_doctype or config.target_api or "GreenCore", reference or str(response.status_code))


def test_connection(settings):
    """Return (ok, message) using a lightweight ping against the base URL."""
    base = (settings.greencore_base_url or "").rstrip("/")
    if not base:
        return False, "Base URL belum diatur."
    try:
        import requests

        response = requests.get(
            base + "/api/method/ping",
            headers=_headers(settings),
            timeout=settings.integration_timeout or 30,
        )
        if response.status_code == 200:
            return True, "Connected"
        return False, f"Failed: HTTP {response.status_code}"
    except Exception as error:  # noqa: BLE001
        return False, f"Failed: {error}"