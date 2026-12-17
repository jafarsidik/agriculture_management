# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Isi `judul` (label Link) untuk Planting Record & Harvest Record yang sudah ada."""

import frappe


def _judul(farm_plot, crop, date_value):
    plot = (
        frappe.db.get_value("Farm Plot", farm_plot, ["plot_name", "plot_code"], as_dict=True)
        if farm_plot else None
    )
    crop_label = frappe.db.get_value("Crop", crop, "crop_name") if crop else ""
    plot_label = (plot.plot_name or plot.plot_code) if plot else ""
    parts = [plot_label, crop_label, str(date_value or "")]
    return " · ".join(p for p in parts if p)


def execute():
    for doctype, date_field in (
        ("Planting Record", "planting_date"),
        ("Harvest Record", "harvest_date"),
    ):
        rows = frappe.get_all(
            doctype, filters={"judul": ["in", ["", None]]},
            fields=["name", "farm_plot", "crop", date_field],
        )
        for row in rows:
            frappe.db.set_value(
                doctype, row.name, "judul",
                _judul(row.farm_plot, row.crop, row.get(date_field)),
            )
    frappe.clear_cache()
