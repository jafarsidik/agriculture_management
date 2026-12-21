"""Whitelisted integration API (dashboard actions + test connection + source data)."""

import json

import frappe
from frappe.utils import now_datetime

from . import engine, providers
from .mapping import find_item_code, safe_get
from .rules import get_rules as get_builtin_rules

SETTINGS = "Agriculture Settings"
ADMIN_ROLES = ("System Manager", "AG Manager")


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
    frappe.only_for(("System Manager", "AG Manager"))
    settings = frappe.get_single(SETTINGS)
    ok, message = providers.get(provider).test_connection(settings)
    if provider != "ERPNext":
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
    frappe.only_for(("System Manager", "AG Manager"))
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
        "enable_erpnext_integration": bool(safe_get(settings, "enable_erpnext_integration")),
        "enable_hrms_integration": bool(safe_get(settings, "enable_hrms_integration")),
        "erpnext": {
            "enabled": bool(safe_get(settings, "enable_erpnext_integration")),
            "status": "Local" if frappe.db.exists("DocType", "Purchase Order") else "Tidak terpasang",
            "last_test": None,
        },
        "greencore": {
            "enabled": bool(safe_get(settings, "enable_greencore_integration")),
            "status": safe_get(settings, "greencore_connection_status") or "Belum diuji",
            "last_test": safe_get(settings, "greencore_last_test"),
        },
        "configurations": {
            "total": len(get_builtin_rules()),
            "enabled": len(get_builtin_rules()) if safe_get(settings, "enable_erpnext_integration") else 0,
            "automatic": len([r for r in get_builtin_rules() if r.get("execution_mode") == "Automatic"]),
        },
        "queue": counts,
        "logs": logs,
        "references": frappe.db.count("External Reference Mapping"),
        "recent_errors": recent_errors,
    }


@frappe.whitelist()
def send_document(doctype, docname):
    """Kirim satu dokumen ke ERPNext memakai rule pertama untuk doctype tersebut."""
    frappe.only_for(("System Manager", "AG Manager", "AG Officer"))
    settings = frappe.get_single(SETTINGS)
    if not safe_get(settings, "enable_erpnext_integration"):
        frappe.throw("Centang Enable Integrations ERPNext di Agriculture Settings terlebih dahulu.")
    matches = [rule for rule in get_builtin_rules() if rule.get("source_doctype") == doctype]
    if not matches:
        frappe.throw(f"Belum ada rule integrasi untuk {doctype}.")
    matches.sort(key=lambda rule: 0 if rule.get("execution_mode") == "Automatic" else 1)
    rule = matches[0]
    doc = frappe.get_doc(doctype, docname)
    meta = frappe.get_meta(doctype)
    if doc.docstatus == 2:
        frappe.throw("Dokumen yang dibatalkan tidak bisa dikirim.")
    if meta.is_submittable and doc.docstatus != 1:
        frappe.throw("Submit dokumen terlebih dahulu sebelum dikirim ke ERPNext.")
    reference = engine.get_reference(
        doctype, docname, rule.get("integration_provider"), rule["integration_name"]
    )
    operation = "Create"
    if reference and reference.get("target_document"):
        target_doctype = reference.get("target_doctype") or rule.get("target_doctype")
        target_name = reference.get("target_document")
        if frappe.db.exists(target_doctype, target_name):
            target_status = frappe.db.get_value(target_doctype, target_name, "docstatus")
            if target_status and int(target_status) != 0:
                frappe.throw(
                    f"Dokumen ERPNext {target_doctype} {target_name} sudah submitted. "
                    "Batalkan/amend manual dulu; sistem tidak membuat duplikat."
                )
            operation = "Update"
    source_hash = engine.source_hash_of(doc)
    queue = engine.enqueue(
        rule["integration_name"], doctype, docname, "Manual",
        operation=operation, source_hash=source_hash,
    )
    engine.set_source_sync_status(doctype, docname, "Menunggu", message="")
    return {"queue": queue, "rule": rule["integration_name"], "operation": operation}


@frappe.whitelist()
def get_rules():
    """Daftar rule bawaan untuk dialog Sync Now."""
    frappe.only_for(ADMIN_ROLES)
    return [
        {"name": rule["integration_name"], "source_doctype": rule["source_doctype"]}
        for rule in get_builtin_rules()
    ]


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
    frappe.only_for(("System Manager", "AG Manager"))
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