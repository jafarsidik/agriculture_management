"""ERPNext adapter.

ERPNext is expected on the same site (auth method "Local"), but a remote site can be
used with API Key/Secret. Procurement is the primary example: Farm Purchase Order ->
Purchase Order (or Material Request, per the rule's parameters/workflow).
"""

import frappe
from frappe.utils import flt

from ..mapping import apply_field_mapping, parse_json, safe_get, safe_password


def _company(settings):
    return (
        safe_get(settings, "erpnext_default_company")
        or frappe.defaults.get_default("company")
        or frappe.db.get_single_value("Global Defaults", "default_company")
    )


def _warehouse(settings, company):
    configured = safe_get(settings, "erpnext_default_warehouse")
    if configured:
        return configured
    if company:
        return frappe.db.get_value("Warehouse", {"company": company, "is_group": 0}, "name")
    return None


def _item_code(farm_input):
    code = frappe.db.get_value("Farm Input", farm_input, "erpnext_item")
    if not code:
        frappe.throw(
            f"Farm Input '{farm_input}' belum dipetakan ke Item ERPNext (isi field erpnext_item)."
        )
    return code


def execute(config, source_doc, settings):
    """Create the configured ERPNext target. Returns (target_doctype, target_name)."""
    params = parse_json(config.get("parameters"))
    workflow = params.get("workflow") or (
        "material_request" if config.get("target_doctype") == "Material Request" else "purchase_order"
    )

    if workflow == "material_request":
        mr_name = _create_material_request(config, source_doc, settings)
        if params.get("create_po_too"):
            po_name = _create_purchase_order(config, source_doc, settings)
            return "Purchase Order", po_name
        return "Material Request", mr_name

    return "Purchase Order", _create_purchase_order(config, source_doc, settings)


def _apply_header(target, config, source_doc):
    for target_field, value in apply_field_mapping(config, source_doc).items():
        if target_field in ("items",):
            continue
        if target.meta.has_field(target_field):
            target.set(target_field, value)


def _create_purchase_order(config, doc, settings):
    company = _company(settings)
    if not company:
        frappe.throw("ERPNext Default Company belum diatur (Agriculture Settings / Global Defaults).")
    warehouse = _warehouse(settings, company)

    po = frappe.new_doc("Purchase Order")
    po.company = company
    po.supplier = doc.get("supplier")
    po.transaction_date = doc.get("order_date")
    po.schedule_date = doc.get("expected_delivery")
    if warehouse:
        po.set_warehouse = warehouse
    _apply_header(po, config, doc)

    for line in doc.get("po_lines") or []:
        po.append(
            "items",
            {
                "item_code": _item_code(line.get("input_item")),
                "qty": flt(line.get("quantity")),
                "uom": line.get("unit"),
                "rate": flt(line.get("unit_price")),
                "warehouse": warehouse,
                "schedule_date": po.schedule_date,
            },
        )
    po.flags.ignore_permissions = True
    po.insert(ignore_permissions=True)
    if safe_get(config, "auto_submit") and not safe_get(config, "approval_required"):
        po.submit()
    return po.name


def _create_material_request(config, doc, settings):
    company = _company(settings)
    if not company:
        frappe.throw("ERPNext Default Company belum diatur (Agriculture Settings / Global Defaults).")
    warehouse = _warehouse(settings, company)

    mr = frappe.new_doc("Material Request")
    mr.company = company
    mr.material_request_type = "Purchase"
    mr.transaction_date = doc.get("order_date")
    mr.schedule_date = doc.get("expected_delivery")
    _apply_header(mr, config, doc)

    for line in doc.get("po_lines") or []:
        mr.append(
            "items",
            {
                "item_code": _item_code(line.get("input_item")),
                "qty": flt(line.get("quantity")),
                "uom": line.get("unit"),
                "warehouse": warehouse,
                "schedule_date": mr.schedule_date,
            },
        )
    mr.flags.ignore_permissions = True
    mr.insert(ignore_permissions=True)
    if safe_get(config, "auto_submit") and not safe_get(config, "approval_required"):
        mr.submit()
    return mr.name


def test_connection(settings):
    """Return (ok, message). Local = same-site ERPNext; else token REST ping."""
    if (safe_get(settings, "erpnext_auth_method") or "Local") == "Local" or not safe_get(settings, "erpnext_site_url"):
        if frappe.db.exists("DocType", "Purchase Order"):
            return True, "Connected (Local)"
        return False, "ERPNext tidak terpasang di site ini."
    try:
        import requests

        url = safe_get(settings, "erpnext_site_url").rstrip("/") + "/api/method/frappe.auth.get_logged_user"
        key = safe_password(settings, "erpnext_api_key")
        secret = safe_password(settings, "erpnext_api_secret")
        response = requests.get(
            url,
            headers={"Authorization": f"token {key}:{secret}"},
            timeout=safe_get(settings, "integration_timeout") or 30,
        )
        if response.status_code == 200:
            return True, "Connected"
        return False, f"Failed: HTTP {response.status_code}"
    except Exception as error:  # noqa: BLE001
        return False, f"Failed: {error}"