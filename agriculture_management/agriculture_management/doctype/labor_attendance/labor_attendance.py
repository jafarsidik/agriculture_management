# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class LaborAttendance(Document):
    def validate(self):
        self._auto_fill_daily_rate()
        self._calc_total_wage()
        self._validate_no_duplicate()

    def _auto_fill_daily_rate(self):
        """Ambil upah harian dari Farm Worker bila belum diisi."""
        if self.worker and not self.daily_wage_rate:
            self.daily_wage_rate = flt(
                frappe.db.get_value("Farm Worker", self.worker, "daily_wage_rate")
            )

    def _calc_total_wage(self):
        """total_wage = hari kerja × upah harian (tanpa hitungan per jam)."""
        if self.status == "Absent":
            self.days_worked = 0
            self.total_wage = 0
            return
        if self.status == "Half Day" and not self.days_worked:
            self.days_worked = 0.5
        self.total_wage = flt(self.days_worked) * flt(self.daily_wage_rate)

    def _validate_no_duplicate(self):
        """Cegah absensi ganda untuk worker + tanggal yang sama."""
        existing = frappe.db.get_value(
            "Labor Attendance",
            {
                "worker": self.worker,
                "attendance_date": self.attendance_date,
                "docstatus": ["!=", 2],
                "name": ["!=", self.name],
            },
            "name",
        )
        if existing:
            frappe.throw(
                _("Attendance for <b>{0}</b> on <b>{1}</b> already exists: {2}").format(
                    self.worker, self.attendance_date, existing
                )
            )