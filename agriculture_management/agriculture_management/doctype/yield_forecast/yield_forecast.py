# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

from agriculture_management.agronomy import ensure_date, fill_from_planting
from agriculture_management.agriculture_management.doctype.planting_record.planting_record import (
    compute_estimated_yield,
)


class YieldForecast(Document):
    def validate(self):
        fill_from_planting(self)
        ensure_date(self, 'forecast_date')

    def on_update(self):
        self._sync_planting_record()
        before = self.get_doc_before_save()
        if before and before.planting_record and before.planting_record != self.planting_record:
            self._sync_planting_record(before.planting_record)

    def after_delete(self):
        self._sync_planting_record()

    def _sync_planting_record(self, planting_record=None):
        planting_record = planting_record or self.planting_record
        if not planting_record or not frappe.db.exists("Planting Record", planting_record):
            return
        pr = frappe.get_doc("Planting Record", planting_record)
        value = compute_estimated_yield(
            crop=pr.crop,
            area_planted=pr.area_planted,
            planting_record=pr.name,
        )
        value = flt(value)
        if flt(pr.estimated_yield) != value:
            pr.db_set("estimated_yield", value, update_modified=True)
