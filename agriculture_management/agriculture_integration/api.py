"""Whitelisted integration API (dashboard actions + test connection + source data)."""

import json

import frappe
from frappe.utils import now_datetime

from . import engine, providers
from .mapping import find_item_code, safe_get

SETTINGS = "Agriculture Settings"
ADMIN_ROLES = ("System Manager", "Master Admin", "Admin")


def _set_if_present(settings, field, value):
    """db_set only when the field exists (safe before/without migrate)."""
    try:
        if settings.meta.has_field(field):
            settings.db_set(field, value)
    except Exception:  # noqa: BLE001
        pass


@frappe.whitelist()
def test_connection(provider):
    """Test ERPNext/GreenCore connectivity and persist the status on Settings."""
    frappe.only_for(("System Manager", "Master Admin"))
    settings = frappe.get_single(SETTINGS)
    ok, message = providers.get(provider).test_connection(settings)
    if provider == "ERPNext":
        _set_if_present(settings, "erpnext_connection_status", message)
        _set_if_present(settings, "erpnext_last_test", now_datetime())
    else:
        _set_if_present(settings, "greencore_connection_status", message)
        _set_if_present(settings, "greencore_last_test", now_datetime())
    return {"ok": ok, "message": message}


@frappe.whitelist()
def run_now(configuration, source_document):
    """Manual synchronization of one source document for one rule."""
    frappe.only_for(ADMIN_ROLES)
    return {"queue": engine.run_manual(configuration, source_document)}


@frappe.whitelist()
def retry_failed_now():
    frappe.only_for(("System Manager", "Master Admin"))
    return {"count": engine.retry_failed()}


@frappe.whitelist()
def get_dashboard():
    settings = frappe.get_single(SETTINGS)
    counts = {status: frappe.db.count("Integration Queue", {"status": status})
              for status in ("Queued", "Processing", "Success", "Failed", "Dead")}
    logs = {status: frappe.db.count("Integration Log", {"execution_status": status})
            for status in ("Success", "Failed", "Skipped")}
    recent_errors = frappe.get_all(
        "Integration Log",
        filters={"execution_status": "Failed"},
        fields=["name", "integration_configuration", "source_doctype", "source_document", "error_message", "execution_timestamp"],
        order_by="creation desc",
        limit_page_length=5,
    )
    return {
        "enable_integrations": bool(safe_get(settings, "enable_integrations")),
        "integration_mode": safe_get(settings, "integration_mode"),
        "erpnext": {
            "enabled": bool(safe_get(settings, "enable_erpnext_integration")),
            "status": safe_get(settings, "erpnext_connection_status") or "Belum diuji",
            "last_test": safe_get(settings, "erpnext_last_test"),
        },
        "greencore": {
            "enabled": bool(safe_get(settings, "enable_greencore_integration")),
            "status": safe_get(settings, "greencore_connection_status") or "Belum diuji",
            "last_test": safe_get(settings, "greencore_last_test"),
        },
        "configurations": {
            "total": frappe.db.count("Integration Configuration"),
            "enabled": frappe.db.count("Integration Configuration", {"enabled": 1}),
            "automatic": frappe.db.count("Integration Configuration", {"enabled": 1, "execution_mode": "Automatic"}),
        },
        "queue": counts,
        "logs": logs,
        "references": frappe.db.count("External Reference Mapping"),
        "recent_errors": recent_errors,
    }


@frappe.whitelist()
def get_source_data(doctype, filters=None, limit=100):
    """Read-only source records for GreenCore pull integrations."""
    frappe.only_for(ADMIN_ROLES)
    parsed = json.loads(filters) if isinstance(filters, str) and filters else (filters or {})
    limit = min(int(limit or 100), 500)
    return frappe.get_all(doctype, filters=parsed, fields=["*"], limit_page_length=limit, ignore_permissions=True)


@frappe.whitelist()
def get_mapping_status():
    """Count agriculture records not yet mapped to an ERPNext Item."""
    frappe.only_for(ADMIN_ROLES)

    def status(doctype, code_field, name_field):
        rows = frappe.get_all(
            doctype,
            fields=["name", code_field, name_field, "erpnext_item"],
            limit_page_length=0,
            ignore_permissions=True,
        )
        unmapped = [row["name"] for row in rows if not row.get("erpnext_item")]
        return {"total": len(rows), "unmapped": len(unmapped), "examples": unmapped[:10]}

    return {
        "farm_inputs": status("Farm Input", "input_code", "input_name"),
        "crops": status("Crop", "crop_code", "crop_name"),
        "erpnext_available": bool(frappe.db.exists("DocType", "Item")),
    }


@frappe.whitelist()
def auto_map_items(dry_run=1):
    """Match Farm Input / Crop to existing ERPNext Items by code, then name.

    Never creates Items; only fills `erpnext_item` on an unambiguous match.
    """
    frappe.only_for(("System Manager", "Master Admin"))
    dry = int(dry_run or 0)
    items = frappe.get_all(
        "Item", fields=["name", "item_code", "item_name"], limit_page_length=0, ignore_permissions=True
    )
    results = []
    for doctype, code_field, name_field in (
        ("Farm Input", "input_code", "input_name"),
        ("Crop", "crop_code", "crop_name"),
    ):
        rows = frappe.get_all(
            doctype,
            fields=["name", code_field, name_field, "erpnext_item"],
            limit_page_length=0,
            ignore_permissions=True,
        )
        for row in rows:
            if row.get("erpnext_item"):
                continue
            match = find_item_code(row.get(code_field), row.get(name_field), items)
            if not match:
                continue
            results.append({"doctype": doctype, "name": row["name"], "item_code": match})
            if not dry:
                frappe.db.set_value(doctype, row["name"], "erpnext_item", match)
    return {"dry_run": bool(dry), "matched": len(results), "results": results[:50]}