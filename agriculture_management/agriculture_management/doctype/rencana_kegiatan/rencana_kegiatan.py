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

    def on_update(self):
        self._ensure_assignment()

    def _ensure_assignment(self):
        """Bila ada `assigned_to`, buat assignment (ToDo) + notifikasi sekali."""
        user = (self.assigned_to or "").strip()
        if not user or not frappe.db.exists("User", user):
            return
        if frappe.db.exists(
            "ToDo",
            {
                "reference_type": self.doctype,
                "reference_name": self.name,
                "allocated_to": user,
                "status": "Open",
            },
        ):
            return
        label = " ".join(
            part
            for part in (self.activity_type, self.farm_plot or self.farm)
            if part
        )
        try:
            from frappe.desk.form.assign_to import add as assign_add

            assign_add(
                {
                    "assign_to": [user],
                    "doctype": self.doctype,
                    "name": self.name,
                    "description": f"Tugas: {label}",
                }
            )
        except Exception:
            frappe.log_error(frappe.get_traceback(), "assign Rencana Kegiatan gagal")

        _notify(user, self.name, label, self.planned_date)


def _notify(user, name, label, planned_date):
    try:
        frappe.get_doc(
            {
                "doctype": "Notification Log",
                "for_user": user,
                "type": "Assignment",
                "document_type": "Rencana Kegiatan",
                "document_name": name,
                "subject": f"Tugas baru: {label} ({planned_date or ''})",
                "email_content": f"Anda ditugaskan: {label}.",
            }
        ).insert(ignore_permissions=True)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "notifikasi Rencana Kegiatan gagal")
