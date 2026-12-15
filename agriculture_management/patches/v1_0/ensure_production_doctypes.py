# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Ensure the production-planning DocTypes and report exist (idempotent).

A failed/aborted `bench migrate` can leave newly added DocTypes uncreated. This
force-reloads them from their JSON and records any real failure in the Error Log
instead of aborting silently.
"""

import frappe

APP = "agriculture_management"
MODULE = "Agriculture Management"
DOCTYPES = [
    "production_plan",
    "production_plan_item",
    "yield_forecast",
    "harvest_schedule",
]
REPORTS = ["production_variance"]


def execute():
    for dn in DOCTYPES:
        try:
            frappe.reload_doc(MODULE, "doctype", dn, force=True)
        except Exception:  # noqa: BLE001
            frappe.log_error(
                frappe.get_traceback(), f"reload production doctype '{dn}' failed"
            )
    for rp in REPORTS:
        try:
            frappe.reload_doc(MODULE, "report", rp, force=True)
        except Exception:  # noqa: BLE001
            frappe.log_error(
                frappe.get_traceback(), f"reload report '{rp}' failed"
            )
    frappe.clear_cache()