# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Remove the retired Sesi Surveyor DocType/report and the Titik Track.sesi field."""

import frappe


def execute():
    if frappe.db.exists("DocType", "Sesi Surveyor"):
        frappe.delete_doc("DocType", "Sesi Surveyor", force=True, ignore_missing=True)
    if frappe.db.exists("Report", "Surveyor Productivity"):
        frappe.delete_doc("Report", "Surveyor Productivity", force=True, ignore_missing=True)
    if frappe.db.exists("DocField", {"parent": "Titik Track", "fieldname": "sesi"}):
        frappe.db.delete("DocField", {"parent": "Titik Track", "fieldname": "sesi"})
    frappe.clear_cache()
