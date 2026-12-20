# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Migrasi data Planting Record lama ke struktur Rencana Tanam baru.

Field lama `seed_source` / `seed_qty` / `seed_cost` dipindahkan ke child table
`Planting Input` (tabel Bibit) agar data historis tetap terlihat di tab baru.
Field lama sendiri dipertahankan (hidden) untuk kompatibilitas laporan/lama.
"""

import frappe
from frappe.utils import flt


def execute():
    rows = frappe.get_all(
        "Planting Record",
        fields=["name", "seed_source", "seed_qty", "seed_cost"],
    )
    for row in rows:
        if not row.seed_source:
            continue
        if frappe.db.exists(
            "Planting Input", {"parent": row.name, "parentfield": "seeds"}
        ):
            continue

        defaults = (
            frappe.db.get_value(
                "Farm Input",
                row.seed_source,
                ["default_uom", "supplier", "unit_price"],
                as_dict=True,
            )
            or frappe._dict()
        )
        quantity = flt(row.seed_qty)
        cost = flt(row.seed_cost)
        unit_price = (cost / quantity) if quantity else flt(defaults.unit_price)

        try:
            frappe.get_doc(
                {
                    "doctype": "Planting Input",
                    "parent": row.name,
                    "parenttype": "Planting Record",
                    "parentfield": "seeds",
                    "idx": 1,
                    "input_item": row.seed_source,
                    "quantity": quantity,
                    "unit": defaults.default_uom,
                    "unit_price": unit_price,
                    "estimated_cost": cost or (quantity * unit_price),
                    "supplier": defaults.supplier,
                }
            ).insert(ignore_permissions=True, ignore_mandatory=True)
        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                f"migrate seed -> Bibit gagal: {row.name}",
            )

    frappe.clear_cache()