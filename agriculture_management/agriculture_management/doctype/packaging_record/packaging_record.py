# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from agriculture_management.agronomy import ensure_date


class PackagingRecord(Document):
    def validate(self):
        ensure_date(self, "packaging_date")
        if not self.items:
            frappe.throw(_("Minimal satu item kemasan harus diisi."))
        self._compute_totals()

    def _compute_totals(self):
        total_units = 0
        total_qty = 0.0
        for row in self.items:
            row.total_qty = flt(row.units) * flt(row.qty_per_unit)
            total_units += int(row.units or 0)
            total_qty += flt(row.total_qty)

        self.total_units = total_units
        self.total_qty = round(total_qty, 4)

        if self.post_harvest_batch:
            batch_unit = frappe.db.get_value(
                "Post Harvest Batch", self.post_harvest_batch, "unit"
            )
            if batch_unit:
                self.unit = batch_unit
                for row in self.items:
                    if not row.unit:
                        row.unit = batch_unit