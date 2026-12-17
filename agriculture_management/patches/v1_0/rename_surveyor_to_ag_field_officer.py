# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Rename DocType Surveyor -> AG Field Officer and field `surveyor` -> `field_officer`.

Runs BEFORE model sync so the existing table/data are renamed in place instead of
being recreated empty.
"""

import frappe

OLD_DOCTYPE = "Surveyor"
NEW_DOCTYPE = "AG Field Officer"
FIELD_DOCTYPES = ("Penugasan", "Device", "Titik Track")


def execute():
    if frappe.db.exists("DocType", OLD_DOCTYPE) and not frappe.db.exists("DocType", NEW_DOCTYPE):
        try:
            frappe.rename_doc("DocType", OLD_DOCTYPE, NEW_DOCTYPE, force=True)
        except Exception:
            frappe.log_error(frappe.get_traceback(), "rename Surveyor -> AG Field Officer failed")

    for doctype in FIELD_DOCTYPES:
        try:
            if frappe.db.has_column(doctype, "surveyor") and not frappe.db.has_column(
                doctype, "field_officer"
            ):
                frappe.db.rename_column(doctype, "surveyor", "field_officer")
            frappe.db.sql(
                """update `tabDocField`
                   set fieldname='field_officer', label='AG Field Officer', options='AG Field Officer'
                   where parent=%s and fieldname='surveyor'""",
                (doctype,),
            )
            frappe.db.sql(
                "update `tabDocType` set title_field='field_officer' "
                "where name=%s and title_field='surveyor'",
                (doctype,),
            )
        except Exception:
            frappe.log_error(
                frappe.get_traceback(), f"rename surveyor field in {doctype} failed"
            )

    try:
        frappe.db.sql(
            "update `tabDocField` set options='AG Field Officer' where options='Surveyor'"
        )
    except Exception:
        frappe.log_error(frappe.get_traceback(), "update link options to AG Field Officer failed")

    frappe.clear_cache()
