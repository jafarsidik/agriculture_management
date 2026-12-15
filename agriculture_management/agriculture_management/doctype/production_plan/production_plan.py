# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from agriculture_management.agronomy import ensure_date, fill_from_planting


class ProductionPlan(Document):
    def validate(self):
        ensure_date(self, 'plan_date')
