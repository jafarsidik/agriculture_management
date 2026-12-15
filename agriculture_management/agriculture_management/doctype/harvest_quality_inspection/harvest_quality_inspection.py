# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from agriculture_management.agronomy import ensure_date


class HarvestQualityInspection(Document):
    def validate(self):
        self._fill_from_batch()
        ensure_date(self, "inspection_date")

    def _fill_from_batch(self):
        """Pull harvest/crop/grade from the batch when left blank."""
        if not self.post_harvest_batch:
            return
        batch = frappe.db.get_value(
            "Post Harvest Batch",
            self.post_harvest_batch,
            ["harvest_record", "crop", "grade"],
            as_dict=True,
        )
        if not batch:
            return
        if not self.harvest_record:
            self.harvest_record = batch.harvest_record
        if not self.crop:
            self.crop = batch.crop
        if not self.grade:
            self.grade = batch.grade