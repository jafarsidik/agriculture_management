# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from agriculture_management.agronomy import ensure_date


class StorageMovement(Document):
    def validate(self):
        ensure_date(self, "movement_date")
        if flt(self.quantity) <= 0:
            frappe.throw(_("Kuantitas harus lebih dari 0."))

        if self.direction == "In" and not self.to_location:
            frappe.throw(_("Arah In membutuhkan lokasi tujuan."))
        if self.direction == "Out" and not self.from_location:
            frappe.throw(_("Arah Out membutuhkan lokasi asal."))
        if self.direction == "Transfer":
            if not (self.from_location and self.to_location):
                frappe.throw(_("Transfer membutuhkan lokasi asal dan tujuan."))
            if self.from_location == self.to_location:
                frappe.throw(_("Lokasi asal dan tujuan tidak boleh sama."))