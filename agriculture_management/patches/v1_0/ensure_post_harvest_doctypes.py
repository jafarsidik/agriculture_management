# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Ensure the post-harvest DocTypes and report exist (idempotent).

A failed/aborted `bench migrate` can leave newly added DocTypes uncreated. This
force-reloads them from their JSON and records any real failure in the Error Log
instead of aborting silently.
"""

import frappe

APP = "agriculture_management"
MODULE = "Agriculture Management"
DOCTYPES = [
    "storage_location",
    "post_harvest_batch",
    "harvest_quality_inspection",
    "packaging_item",
    "packaging_record",
    "storage_movement",
]
REPORTS = ["product_traceability"]


def execute():
    for dn in DOCTYPES:
        try:
            frappe.reload_doc(MODULE, "doctype", dn, force=True)
        except Exception:  # noqa: BLE001
            frappe.log_error(
                frappe.get_traceback(), f"reload post-harvest doctype '{dn}' failed"
            )
    for rp in REPORTS:
        try:
            frappe.reload_doc(MODULE, "report", rp, force=True)
        except Exception:  # noqa: BLE001
            frappe.log_error(
                frappe.get_traceback(), f"reload report '{rp}' failed"
            )
    frappe.clear_cache()