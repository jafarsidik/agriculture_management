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
	if not surveyor and user:
		# Sudah ada Surveyor untuk user ini (mis. hasil migrasi) → pakai yang itu.
		surveyor = frappe.db.get_value("Surveyor", {"user": user}, "name")

	if is_field_officer:
		nama = cstr(doc.get("employee_name") or doc.name)
		status = "Libur" if cstr(doc.get("status")) == "Left" else "Aktif"
		if surveyor:
			frappe.db.set_value(
				"Surveyor",
				surveyor,
				{"nama": nama, "user": user or None, "employee": doc.name, "status": status},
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

def _sync_all():
	"""Sinkronkan semua Employee ber-AG Field Officer ke profil Surveyor."""
	if not frappe.db.exists("DocType", "Employee"):
		return 0
	fields = {f.fieldname for f in frappe.get_meta("Employee").fields}
	if "ag_field_officer" not in fields:
		return 0
	count = 0
	for row in frappe.get_all("Employee", filters={"ag_field_officer": 1}, pluck="name"):
		sync_field_officer(frappe.get_doc("Employee", row))
		count += 1
	return count


@frappe.whitelist()
def resync_field_officers():
	"""Buat/perbarui profil Surveyor + Role AG Field Officer dari Employee."""
	roles = set(frappe.get_roles())
	if not roles.intersection({"System Manager", "AG Manager"}):
		frappe.throw("Hanya AG Manager yang boleh menyinkronkan.", frappe.PermissionError)
	count = _sync_all()
	frappe.clear_cache()
	return {"synced": count}
