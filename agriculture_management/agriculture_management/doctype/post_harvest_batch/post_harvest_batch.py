# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, nowdate

from agriculture_management.agronomy import ensure_date


class PostHarvestBatch(Document):
    def validate(self):
        self._fill_from_harvest()
        ensure_date(self, "batch_date")
        # `validate` runs after the naming series assigned `self.name`, and a
        # manually supplied code is kept as-is.
        if not self.trace_code:
            day = str(self.harvest_date or self.batch_date or nowdate()).replace("-", "")
            self.trace_code = f"TRC-{day}-{self.name}"
        if flt(self.quantity) <= 0:
            frappe.throw(_("Kuantitas batch harus lebih dari 0."))

    def _fill_from_harvest(self):
        """Inherit farm/plot/crop/season/date/quantity from the harvest."""
        if not self.harvest_record:
            return
        harvest = frappe.db.get_value(
            "Harvest Record",
            self.harvest_record,
            ["farm", "farm_plot", "crop", "season", "harvest_date", "total_net_weight"],
            as_dict=True,
        )
        if not harvest:
            return

        for fieldname in ("farm", "farm_plot", "crop", "season"):
            if not getattr(self, fieldname):
                setattr(self, fieldname, harvest.get(fieldname))
        if not self.harvest_date:
            self.harvest_date = harvest.get("harvest_date")
        if not self.quantity:
            self.quantity = flt(harvest.get("total_net_weight"))
        if not self.grade:
            grades = frappe.get_all(
                "Harvest Line",
                filters={"parent": self.harvest_record, "parenttype": "Harvest Record"},
                pluck="grade",
                limit=1,
            )
            if grades:
                self.grade = grades[0]