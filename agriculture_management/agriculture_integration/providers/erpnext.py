"""ERPNext adapter.

ERPNext is expected on the same site (auth method "Local"), but a remote site can be
used with API Key/Secret. Handlers are selected by the rule's target DocType; all of
them create a Draft unless the rule sets `auto_submit` (and no approval requirement).
"""

import frappe
from frappe.utils import flt, nowdate

from ..mapping import apply_field_mapping, parse_json, safe_get, safe_password


def _company(settings=None):
    return (
        frappe.db.get_default("company")
        or frappe.db.get_single_value("Global Defaults", "default_company")
    )


def _warehouse(settings, company):
    if company:
        return frappe.db.get_value("Warehouse", {"company": company, "is_group": 0}, "name")
    return None


def _uom(unit, params=None):
    params = params or {}
    if unit and frappe.db.exists("UOM", unit):
        return unit
    fallback = params.get("default_uom") or "Nos"
    if frappe.db.exists("UOM", fallback):
        return fallback
    return unit or fallback


def _input_item(farm_input):
    code = frappe.db.get_value("Farm Input", farm_input, "erpnext_item")
    if not code:
        frappe.throw(f"Farm Input '{farm_input}' belum dipetakan ke Item ERPNext (isi field erpnext_item).")
    return code


def _crop_item(crop, params=None):
    params = params or {}
    code = frappe.db.get_value("Crop", crop, "erpnext_item") if crop else None
    code = code or params.get("item_code")
    if not code:
        frappe.throw(f"Crop '{crop}' belum dipetakan ke Item ERPNext (isi Crop.erpnext_item).")
    return code


def _apply_header(target, config, source_doc):
    for target_field, value in apply_field_mapping(config, source_doc).items():
        if target_field == "items":
            continue
        if target.meta.has_field(target_field):
            target.set(target_field, value)


def _maybe_submit(config, doc):
    if safe_get(config, "auto_submit") and not safe_get(config, "approval_required"):
        doc.submit()


# --- procurement ------------------------------------------------------------


def _create_purchase_order(config, doc, settings):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    if not company:
        frappe.throw("ERPNext Default Company belum diatur (Agriculture Settings / Global Defaults).")
    warehouse = params.get("warehouse") or _warehouse(settings, company)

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
                "item_code": _input_item(line.get("input_item")),
                "qty": flt(line.get("quantity")),
                "uom": _uom(line.get("unit"), params),
                "rate": flt(line.get("unit_price")),
                "warehouse": warehouse,
                "schedule_date": po.schedule_date,
            },
        )
    po.flags.ignore_permissions = True
    po.insert(ignore_permissions=True)
    _maybe_submit(config, po)
    return po.name


def _create_material_request(config, doc, settings):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    if not company:
        frappe.throw("ERPNext Default Company belum diatur (Agriculture Settings / Global Defaults).")
    warehouse = params.get("warehouse") or _warehouse(settings, company)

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
                "item_code": _input_item(line.get("input_item")),
                "qty": flt(line.get("quantity")),
                "uom": _uom(line.get("unit"), params),
                "warehouse": warehouse,
                "schedule_date": mr.schedule_date,
            },
        )
    mr.flags.ignore_permissions = True
    mr.insert(ignore_permissions=True)
    _maybe_submit(config, mr)
    return mr.name


# --- sales ------------------------------------------------------------------


def _create_sales_order(config, doc, settings):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    if not company:
        frappe.throw("ERPNext Default Company belum diatur.")
    warehouse = params.get("warehouse") or _warehouse(settings, company)

    so = frappe.new_doc("Sales Order")
    so.company = company
    so.customer = doc.get("customer")
    so.transaction_date = doc.get("order_date")
    so.delivery_date = doc.get("delivery_date")
    if warehouse:
        so.set_warehouse = warehouse
    _apply_header(so, config, doc)

    for line in doc.get("sales_lines") or []:
        so.append(
            "items",
            {
                "item_code": _crop_item(line.get("crop"), params),
                "qty": flt(line.get("quantity")),
                "uom": _uom(line.get("unit"), params),
                "rate": flt(line.get("unit_price")),
                "delivery_date": so.delivery_date,
                "warehouse": warehouse,
            },
        )
    so.flags.ignore_permissions = True
    so.insert(ignore_permissions=True)
    _maybe_submit(config, so)
    return so.name


def _linked_target(doc, target_doctype):
    return frappe.db.get_value(
        "External Reference Mapping",
        {
            "source_doctype": doc.doctype,
            "source_document": doc.name,
            "target_system": "ERPNext",
            "target_doctype": target_doctype,
        },
        "target_document",
    )


def _create_sales_invoice(config, doc, settings):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    if not company:
        frappe.throw("ERPNext Default Company belum diatur.")

    si = frappe.new_doc("Sales Invoice")
    si.company = company
    si.customer = doc.get("customer")
    si.posting_date = doc.get("order_date") or nowdate()
    _apply_header(si, config, doc)

    so_name = _linked_target(doc, "Sales Order")
    if so_name and frappe.db.exists("Sales Order", so_name):
        so = frappe.get_doc("Sales Order", so_name)
        for item in so.items:
            si.append(
                "items",
                {
                    "item_code": item.item_code,
                    "item_name": item.item_name,
                    "qty": item.qty,
                    "uom": item.uom,
                    "rate": item.rate,
                    "sales_order": so.name,
                    "so_detail": item.name,
                },
            )
    else:
        for line in doc.get("sales_lines") or []:
            si.append(
                "items",
                {
                    "item_code": _crop_item(line.get("crop"), params),
                    "qty": flt(line.get("quantity")),
                    "uom": _uom(line.get("unit"), params),
                    "rate": flt(line.get("unit_price")),
                },
            )
    si.flags.ignore_permissions = True
    si.insert(ignore_permissions=True)
    if doc.doctype == "Farm Sales Order":
        frappe.db.set_value("Farm Sales Order", doc.name, "sales_invoice", si.name)
    _maybe_submit(config, si)
    return si.name


# --- finance / inventory / asset -------------------------------------------


def _create_journal_entry(config, doc, settings):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    expense_account = params.get("expense_account") or frappe.db.get_value(
        "Company", company, "default_expense_account"
    )
    credit_account = (
        params.get("credit_account")
        or frappe.db.get_value("Company", company, "default_payable_account")
        or frappe.db.get_value("Company", company, "default_bank_account")
    )
    if not company or not expense_account or not credit_account:
        frappe.throw(
            "Company/default expense account/default payable account belum tersedia untuk Journal Entry."
        )
    amount = flt(doc.get("grand_total") or doc.get("amount"))
    cost_center = params.get("cost_center") or frappe.db.get_value("Company", company, "cost_center")

    je = frappe.new_doc("Journal Entry")
    je.voucher_type = params.get("voucher_type") or "Journal Entry"
    je.posting_date = doc.get("expense_date") or nowdate()
    je.company = company
    je.user_remark = f"{doc.get('expense_category')}: {doc.get('description') or ''}"
    je.append(
        "accounts",
        {
            "account": expense_account,
            "debit_in_account_currency": amount,
            "cost_center": cost_center,
        },
    )
    je.append("accounts", {"account": credit_account, "credit_in_account_currency": amount})
    je.flags.ignore_permissions = True
    je.insert(ignore_permissions=True)
    _maybe_submit(config, je)
    return je.name


def _create_stock_entry(config, doc, settings):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    warehouse = params.get("warehouse") or _warehouse(settings, company)
    if not company:
        frappe.throw("ERPNext Default Company belum diatur.")

    transaction_type = doc.get("transaction_type") or ""
    entry_type = params.get("stock_entry_type") or (
        "Material Receipt" if transaction_type.startswith("In") else "Material Issue"
    )

    se = frappe.new_doc("Stock Entry")
    se.stock_entry_type = entry_type
    se.company = company
    se.posting_date = doc.get("transaction_date") or nowdate()
    se.set_posting_time = 1
    row = {
        "item_code": _input_item(doc.get("input_item")),
        "qty": flt(doc.get("quantity")),
        "uom": _uom(doc.get("unit"), params),
    }
    if entry_type == "Material Receipt":
        row["t_warehouse"] = warehouse
    else:
        row["s_warehouse"] = warehouse
    se.append("items", row)
    se.flags.ignore_permissions = True
    se.insert(ignore_permissions=True)
    _maybe_submit(config, se)
    return se.name


def _create_asset(config, doc, settings):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    item_code = params.get("item_code") or doc.get("erpnext_asset_item")
    location = params.get("location") or doc.get("erpnext_location")
    asset_category = params.get("asset_category") or doc.get("erpnext_asset_category")
    if not company or not item_code or not location:
        frappe.throw(
            "Set Company + ERPNext Asset Item/Location pada Farm Equipment (atau parameter rule)."
        )

    asset = frappe.new_doc("Asset")
    asset.company = company
    asset.asset_name = doc.get("equipment_name")
    asset.item_code = item_code
    asset.location = location
    asset.purchase_date = doc.get("purchase_date") or nowdate()
    asset.available_for_use_date = params.get("available_for_use_date") or asset.purchase_date
    asset.gross_purchase_amount = flt(doc.get("purchase_value"))
    if asset_category:
        asset.asset_category = asset_category
    asset.flags.ignore_permissions = True
    asset.insert(ignore_permissions=True)
    _maybe_submit(config, asset)
    return asset.name


# --- routing / connectivity -------------------------------------------------


# --- update existing draft targets (idempotent upsert) --------------------


def _update_purchase_order(config, doc, settings, name):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    warehouse = params.get("warehouse") or _warehouse(settings, company)
    po = frappe.get_doc("Purchase Order", name)
    po.company = company
    po.supplier = doc.get("supplier")
    po.transaction_date = doc.get("order_date")
    po.schedule_date = doc.get("expected_delivery")
    if warehouse:
        po.set_warehouse = warehouse
    _apply_header(po, config, doc)
    po.set("items", [])
    for line in doc.get("po_lines") or []:
        po.append(
            "items",
            {
                "item_code": _input_item(line.get("input_item")),
                "qty": flt(line.get("quantity")),
                "uom": _uom(line.get("unit"), params),
                "rate": flt(line.get("unit_price")),
                "warehouse": warehouse,
                "schedule_date": po.schedule_date,
            },
        )
    po.flags.ignore_permissions = True
    po.save(ignore_permissions=True)
    _maybe_submit(config, po)
    return po.name


def _update_sales_order(config, doc, settings, name):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    warehouse = params.get("warehouse") or _warehouse(settings, company)
    so = frappe.get_doc("Sales Order", name)
    so.company = company
    so.customer = doc.get("customer")
    so.transaction_date = doc.get("order_date")
    so.delivery_date = doc.get("delivery_date")
    if warehouse:
        so.set_warehouse = warehouse
    _apply_header(so, config, doc)
    so.set("items", [])
    for line in doc.get("sales_lines") or []:
        so.append(
            "items",
            {
                "item_code": _crop_item(line.get("crop"), params),
                "qty": flt(line.get("quantity")),
                "uom": _uom(line.get("unit"), params),
                "rate": flt(line.get("unit_price")),
                "delivery_date": so.delivery_date,
                "warehouse": warehouse,
            },
        )
    so.flags.ignore_permissions = True
    so.save(ignore_permissions=True)
    _maybe_submit(config, so)
    return so.name


def _update_sales_invoice(config, doc, settings, name):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    si = frappe.get_doc("Sales Invoice", name)
    si.company = company
    si.customer = doc.get("customer")
    si.posting_date = doc.get("order_date") or nowdate()
    _apply_header(si, config, doc)
    si.set("items", [])
    so_name = _linked_target(doc, "Sales Order")
    if so_name and frappe.db.exists("Sales Order", so_name):
        so = frappe.get_doc("Sales Order", so_name)
        for item in so.items:
            si.append(
                "items",
                {
                    "item_code": item.item_code,
                    "item_name": item.item_name,
                    "qty": item.qty,
                    "uom": item.uom,
                    "rate": item.rate,
                    "sales_order": so.name,
                    "so_detail": item.name,
                },
            )
    else:
        for line in doc.get("sales_lines") or []:
            si.append(
                "items",
                {
                    "item_code": _crop_item(line.get("crop"), params),
                    "qty": flt(line.get("quantity")),
                    "uom": _uom(line.get("unit"), params),
                    "rate": flt(line.get("unit_price")),
                },
            )
    si.flags.ignore_permissions = True
    si.save(ignore_permissions=True)
    _maybe_submit(config, si)
    return si.name


def _update_journal_entry(config, doc, settings, name):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    expense_account = params.get("expense_account") or frappe.db.get_value(
        "Company", company, "default_expense_account"
    )
    credit_account = (
        params.get("credit_account")
        or frappe.db.get_value("Company", company, "default_payable_account")
        or frappe.db.get_value("Company", company, "default_bank_account")
    )
    if not company or not expense_account or not credit_account:
        frappe.throw("Company/default expense/payable account belum tersedia untuk Journal Entry.")
    amount = flt(doc.get("grand_total") or doc.get("amount"))
    cost_center = params.get("cost_center") or frappe.db.get_value("Company", company, "cost_center")
    je = frappe.get_doc("Journal Entry", name)
    je.voucher_type = params.get("voucher_type") or "Journal Entry"
    je.posting_date = doc.get("expense_date") or nowdate()
    je.company = company
    je.user_remark = f"{doc.get('expense_category')}: {doc.get('description') or ''}"
    je.set("accounts", [])
    je.append(
        "accounts",
        {
            "account": expense_account,
            "debit_in_account_currency": amount,
            "cost_center": cost_center,
        },
    )
    je.append("accounts", {"account": credit_account, "credit_in_account_currency": amount})
    je.flags.ignore_permissions = True
    je.save(ignore_permissions=True)
    _maybe_submit(config, je)
    return je.name


def _update_stock_entry(config, doc, settings, name):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    warehouse = params.get("warehouse") or _warehouse(settings, company)
    if not company:
        frappe.throw("ERPNext Default Company belum diatur.")
    transaction_type = doc.get("transaction_type") or ""
    entry_type = params.get("stock_entry_type") or (
        "Material Receipt" if transaction_type.startswith("In") else "Material Issue"
    )
    se = frappe.get_doc("Stock Entry", name)
    se.stock_entry_type = entry_type
    se.company = company
    se.posting_date = doc.get("transaction_date") or nowdate()
    se.set_posting_time = 1
    row = {
        "item_code": _input_item(doc.get("input_item")),
        "qty": flt(doc.get("quantity")),
        "uom": _uom(doc.get("unit"), params),
    }
    if entry_type == "Material Receipt":
        row["t_warehouse"] = warehouse
    else:
        row["s_warehouse"] = warehouse
    se.set("items", [row])
    se.flags.ignore_permissions = True
    se.save(ignore_permissions=True)
    _maybe_submit(config, se)
    return se.name


def _update_asset(config, doc, settings, name):
    params = parse_json(config.get("parameters"))
    company = params.get("company") or _company(settings)
    item_code = params.get("item_code") or doc.get("erpnext_asset_item")
    location = params.get("location") or doc.get("erpnext_location")
    asset_category = params.get("asset_category") or doc.get("erpnext_asset_category")
    if not company or not item_code or not location:
        frappe.throw(
            "Set Company + ERPNext Asset Item/Location pada Farm Equipment (atau parameter rule)."
        )
    asset = frappe.get_doc("Asset", name)
    asset.company = company
    asset.asset_name = doc.get("equipment_name")
    asset.item_code = item_code
    asset.location = location
    asset.purchase_date = doc.get("purchase_date") or nowdate()
    asset.available_for_use_date = params.get("available_for_use_date") or asset.purchase_date
    asset.gross_purchase_amount = flt(doc.get("purchase_value"))
    if asset_category:
        asset.asset_category = asset_category
    asset.flags.ignore_permissions = True
    asset.save(ignore_permissions=True)
    _maybe_submit(config, asset)
    return asset.name


UPDATE_HANDLERS = {
    "Purchase Order": _update_purchase_order,
    "Sales Order": _update_sales_order,
    "Sales Invoice": _update_sales_invoice,
    "Journal Entry": _update_journal_entry,
    "Stock Entry": _update_stock_entry,
    "Asset": _update_asset,
}


def update(config, source_doc, settings, target_document):
    """Update dokumen ERPNext Draft yang sudah ada (tanpa membuat duplikat)."""
    target = config.get("target_doctype")
    handler = UPDATE_HANDLERS.get(target)
    if not handler:
        frappe.throw(f"Update target ERPNext '{target}' belum didukung.")
    return target, handler(config, source_doc, settings, target_document)


HANDLERS = {
    "Purchase Order": _create_purchase_order,
    "Material Request": _create_material_request,
    "Sales Order": _create_sales_order,
    "Sales Invoice": _create_sales_invoice,
    "Journal Entry": _create_journal_entry,
    "Stock Entry": _create_stock_entry,
    "Asset": _create_asset,
}


def execute(config, source_doc, settings):
    """Create the configured ERPNext target. Returns (target_doctype, target_name)."""
    target = config.get("target_doctype")
    params = parse_json(config.get("parameters"))

    if params.get("workflow") == "material_request":
        mr = _create_material_request(config, source_doc, settings)
        if params.get("create_po_too"):
            return "Purchase Order", _create_purchase_order(config, source_doc, settings)
        return "Material Request", mr

    handler = HANDLERS.get(target)
    if not handler:
        frappe.throw(f"Target ERPNext '{target}' belum didukung oleh adapter.")
    return target, handler(config, source_doc, settings)


def test_connection(settings):
    """Integrasi ERPNext lokal (satu site). Tidak ada koneksi remote lagi."""
    if frappe.db.exists("DocType", "Purchase Order"):
        return True, "Connected (Local)"
    return False, "ERPNext tidak terpasang di site ini."
