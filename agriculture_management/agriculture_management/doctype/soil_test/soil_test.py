# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from agriculture_management.agronomy import ensure_date, fill_from_planting


class SoilTest(Document):
    def validate(self):
        fill_from_planting(self)
        ensure_date(self, 'test_date')
