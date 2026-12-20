# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Sinkronisasi Employee (HR) -> profil AG Field Officer & Role AG Field Officer.

Employee adalah master orang; user cukup mengisi Employee sekali. Saat
`ag_field_officer` dicentang, profil AG Field Officer dibuat/diperbarui otomatis dan
Role `AG Field Officer` diberikan ke user terkait.
"""

import frappe
from frappe.utils import cstr


def _hrms_integration_enabled():
	try:
		settings = frappe.get_single("Agriculture Settings")
		if settings.meta.has_field("enable_hrms_integration"):
			return bool(settings.get("enable_hrms_integration"))
	except Exception:
		pass
	return True


def sync_field_officer(doc, method=None):
	if not _hrms_integration_enabled():
		return
	user = cstr(doc.get("user_id")).strip()
	is_field_officer = bool(doc.get("ag_field_officer"))
	field_officer = frappe.db.get_value("AG Field Officer", {"employee": doc.name}, "name")
	if not field_officer and user:
		# Sudah ada AG Field Officer untuk user ini (mis. hasil migrasi) → pakai yang itu.
		field_officer = frappe.db.get_value("AG Field Officer", {"user": user}, "name")

	if is_field_officer:
		nama = cstr(doc.get("employee_name") or doc.name)
		status = "Libur" if cstr(doc.get("status")) == "Left" else "Aktif"
		if field_officer:
			frappe.db.set_value(
				"AG Field Officer",
				field_officer,
				{"nama": nama, "user": user or None, "employee": doc.name, "status": status},
			)
		else:
			frappe.get_doc(
				{
					"doctype": "AG Field Officer",
					"employee": doc.name,
					"nama": nama,
					"user": user or None,
					"status": status,
				}
			).insert(ignore_permissions=True)
		if user and frappe.db.exists("User", user) and "AG Field Officer" not in frappe.get_roles(user):
			frappe.get_doc("User", user).add_roles("AG Field Officer")
	else:
		if field_officer:
			frappe.db.set_value("AG Field Officer", field_officer, {"status": "Libur"})
		if user and frappe.db.exists("User", user) and "AG Field Officer" in frappe.get_roles(user):
			frappe.get_doc("User", user).remove_roles("AG Field Officer")

def _sync_all():
	"""Sinkronkan semua Employee ber-AG Field Officer ke profil AG Field Officer."""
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
	"""Buat/perbarui profil AG Field Officer + Role AG Field Officer dari Employee."""
	roles = set(frappe.get_roles())
	if not roles.intersection({"System Manager", "AG Manager"}):
		frappe.throw("Hanya AG Manager yang boleh menyinkronkan.", frappe.PermissionError)
	count = _sync_all()
	frappe.clear_cache()
	return {"synced": count}
