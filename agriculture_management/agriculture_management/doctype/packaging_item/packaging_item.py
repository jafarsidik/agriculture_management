# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

from frappe.model.document import Document
from frappe.utils import flt


class PackagingItem(Document):
    def validate(self):
        self.total_qty = flt(self.units) * flt(self.qty_per_unit)