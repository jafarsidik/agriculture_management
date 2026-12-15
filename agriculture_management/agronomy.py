# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

"""Shared agronomy helpers."""

import frappe
from frappe.utils import today


def fill_from_planting(doc):
    """Copy farm/plot/crop/season from the linked Planting Record."""
    if not doc.get("planting_record"):
        return
    pr = frappe.db.get_value(
        "Planting Record",
        doc.planting_record,
        ["farm", "farm_plot", "crop", "season"],
        as_dict=True,
    )
    if not pr:
        return
    for field in ("farm", "farm_plot", "crop", "season"):
        if not doc.get(field):
            doc.set(field, pr.get(field))


def ensure_date(doc, field):
    if not doc.get(field):
        doc.set(field, today())
