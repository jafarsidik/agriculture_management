# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import today


class RencanaKegiatan(Document):
    def validate(self):
        # Tandai tanggal realisasi saat rencana diselesaikan.
        if self.status == "Selesai" and not self.actual_date:
            self.actual_date = today()