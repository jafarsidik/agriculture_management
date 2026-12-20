# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Pindahkan Penugasan (DocType lama) ke child table AG Field Officer.assignments."""

import frappe
from frappe.utils import cstr


def execute():
    if not frappe.db.table_exists("Penugasan"):
        return

    skipped = 0
    rows = frappe.db.sql(
        """select name, field_officer, farm, wilayah, periode, status
           from `tabPenugasan`""",
        as_dict=True,
    )
    for row in rows:
        if not row.field_officer or not frappe.db.exists("AG Field Officer", row.field_officer):
            skipped += 1
            continue
        if not row.farm:
            skipped += 1
            continue

        doc = frappe.get_doc("AG Field Officer", row.field_officer)
        exists = any(
            item.farm == row.farm and (item.wilayah or "") == (row.wilayah or "")
            for item in doc.get("assignments") or []
        )
        if exists:
            continue
        doc.append(
            "assignments",
            {
                "farm": row.farm,
                "wilayah": row.wilayah,
                "status": "Aktif" if cstr(row.status) == "Berjalan" else "Nonaktif",
                "notes": f"Migrasi Penugasan {row.name}"
                + (f"; periode: {row.periode}" if row.periode else ""),
            },
        )
        doc.flags.ignore_permissions = True
        doc.save(ignore_permissions=True)

    if skipped:
        frappe.log_error(
            f"{skipped} Penugasan tidak bisa dipetakan ke AG Field Officer; DocType tidak dihapus.",
            "migrate_penugasan_to_child",
        )
    elif frappe.db.exists("DocType", "Penugasan"):
        try:
            frappe.delete_doc("DocType", "Penugasan", force=True, ignore_permissions=True)
        except Exception:
            frappe.log_error(frappe.get_traceback(), "hapus DocType Penugasan gagal")

    frappe.clear_cache()