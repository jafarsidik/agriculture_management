# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Sinkronisasi Employee (HR) -> profil Surveyor & Role AG Field Officer.

Employee adalah master orang; user cukup mengisi Employee sekali. Saat
`ag_field_officer` dicentang, profil Surveyor dibuat/diperbarui otomatis dan
Role `AG Field Officer` diberikan ke user terkait.
"""

import frappe
from frappe.utils import cstr


def sync_field_officer(doc, method=None):
	user = cstr(doc.get("user_id")).strip()
	is_field_officer = bool(doc.get("ag_field_officer"))
	surveyor = frappe.db.get_value("Surveyor", {"employee": doc.name}, "name")

	if is_field_officer:
		nama = cstr(doc.get("employee_name") or doc.name)
		status = "Libur" if cstr(doc.get("status")) == "Left" else "Aktif"
		if surveyor:
			frappe.db.set_value(
				"Surveyor", surveyor, {"nama": nama, "user": user or None, "status": status}
			)
		else:
			frappe.get_doc(
				{
					"doctype": "Surveyor",
					"employee": doc.name,
					"nama": nama,
					"user": user or None,
					"status": status,
				}
			).insert(ignore_permissions=True)
		if user and frappe.db.exists("User", user) and "AG Field Officer" not in frappe.get_roles(user):
			frappe.get_doc("User", user).add_roles("AG Field Officer")
	else:
		if surveyor:
			frappe.db.set_value("Surveyor", surveyor, {"status": "Libur"})
		if user and frappe.db.exists("User", user) and "AG Field Officer" in frappe.get_roles(user):
			frappe.get_doc("User", user).remove_roles("AG Field Officer")