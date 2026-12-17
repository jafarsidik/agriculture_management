# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

"""Helper identitas untuk seeder demo (Employee-centric).

Membuat **User + Employee (AG Field Officer)** sehingga profil `AG Field Officer`
terbentuk dengan `user` terisi — supaya login aplikasi mobile bisa dipakai saat
demo. Idempoten (aman dijalankan berulang).

Password demo: `Demo@12345`.
"""

import frappe

DEMO_PASSWORD = "Demo@12345"
FIELD_ROLE = "AG Field Officer"


def _insert(doc):
    return frappe.get_doc(doc).insert(
        ignore_permissions=True, ignore_mandatory=True, ignore_links=True
    )


def ensure_role(role=FIELD_ROLE):
    if not frappe.db.exists("Role", role):
        _insert({"doctype": "Role", "role_name": role, "desk_access": 1})


def demo_user(email, full_name, role=FIELD_ROLE):
    """Get-or-create a demo login and grant `role`."""
    if frappe.db.exists("User", email):
        user = frappe.get_doc("User", email)
    else:
        user = _insert(
            {
                "doctype": "User",
                "email": email,
                "first_name": full_name,
                "enabled": 1,
                "send_welcome_email": 0,
                "new_password": DEMO_PASSWORD,
            }
        )
    if role:
        ensure_role(role)
        if role not in frappe.get_roles(user.name):
            user.add_roles(role)
    return user


def demo_employee(user, full_name):
    """Get-or-create an Employee flagged AG Field Officer (needs a Company)."""
    existing = frappe.db.get_value("Employee", {"user_id": user.name}, "name")
    if existing:
        return existing
    company = frappe.defaults.get_global_default("company") or frappe.db.get_value(
        "Company", {}, "name"
    )
    if not company:
        return None
    return _insert(
        {
            "doctype": "Employee",
            "naming_series": "HR-EMP-",
            "first_name": full_name,
            "employee_name": full_name,
            "user_id": user.name,
            "company": company,
            "status": "Active",
            "date_of_joining": "2026-01-01",
            "date_of_birth": "1990-01-01",
            "gender": "Other",
            "ag_field_officer": 1,
        }
    ).name


def demo_field_officer(region, idx):
    """Create a demo field officer (User + Employee) and its AG Field Officer profile.

    Returns (field_officer_doc, user_doc). Falls back to a bare AG Field Officer when the site
    has no Company (so Employee cannot be created).
    """
    full_name = f"Field Officer {region}"
    user = demo_user(f"ag.field{idx + 1}@demo.local", full_name)
    employee = demo_employee(user, full_name)

    name = None
    if employee:
        name = frappe.db.get_value("AG Field Officer", {"employee": employee}, "name")
    if not name:
        name = frappe.db.get_value("AG Field Officer", {"user": user.name}, "name")
    if not name:
        name = _insert(
            {
                "doctype": "AG Field Officer",
                "naming_series": "SRV-.####",
                "nama": full_name,
                "user": user.name,
                "employee": employee,
                "status": "Aktif",
            }
        ).name
    return frappe.get_doc("AG Field Officer", name), user