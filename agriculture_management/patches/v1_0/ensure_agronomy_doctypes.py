# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Ensure the agronomy DocTypes exist (idempotent).

`bench migrate` can miss a DocType when an earlier one fails or the meta cache is
stale. This forces a reload of the agronomy DocTypes from their JSON so they are
(re)created; any failure is written to the Error Log with the real reason.
"""

import frappe

APP = "agriculture_management"
MODULE = "Agriculture Management"
DOCTYPES = [
    "crop_observation",
    "soil_test",
    "plant_health_assessment",
    "crop_nutrient_plan",
    "crop_nutrient_plan_item",
    "crop_treatment_plan",
    "crop_treatment_plan_item",
]


def execute():
    for dn in DOCTYPES:
        try:
            frappe.reload_doc(MODULE, "doctype", dn, force=True)
        except Exception:  # noqa: BLE001
            frappe.log_error(frappe.get_traceback(), f"reload agronomy doctype '{dn}' failed")
    frappe.clear_cache()