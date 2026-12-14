"""Kelompok tani/koperasi & penyuluh (FASE 5).

Penyuluh mendampingi satu/lebih Kelompok Tani. Endpoint ini memberi ringkasan
progres kelompok dan memungkinkan broadcast Rencana Kegiatan ke semua petak
anggotanya (dipakai aplikasi mobile untuk beranda Penyuluh).
"""

import frappe
from frappe.utils import cstr, getdate

from . import _mobile


def _resolve_penyuluh():
    user = _mobile.resolve_field_user()
    if user.get("kind") != "penyuluh":
        frappe.throw(
            "Hanya akun Penyuluh yang dapat mengakses fitur ini.", frappe.PermissionError
        )
    return user


@frappe.whitelist()
def get_kelompok_overview(kelompok=None):
    """Ringkasan tiap kelompok yang didampingi: kebun, petak, progres, rencana."""
    penyuluh = _resolve_penyuluh()
    filters = {"penyuluh": penyuluh["name"]}
    if kelompok:
        filters["name"] = kelompok

    rows = frappe.get_all(
        "Kelompok Tani",
        filters=filters,
        fields=["name", "nama", "wilayah", "ketua", "status"],
        order_by="nama asc",
        ignore_permissions=True,
    )

    result = []
    for row in rows:
        farms = frappe.get_all(
            "Farm",
            filters={"kelompok": row["name"]},
            fields=["name", "farm_name"],
            ignore_permissions=True,
        )
        farm_names = [farm["name"] for farm in farms]
        plots = (
            frappe.get_all(
                "Farm Plot",
                filters={"farm": ["in", farm_names]},
                fields=["name", "target_plants"],
                ignore_permissions=True,
            )
            if farm_names
            else []
        )
        plot_names = [plot["name"] for plot in plots]
        planted = (
            frappe.db.count(
                "Plant Geotag",
                {"farm_plot": ["in", plot_names], "status_validasi": ["!=", "Ditolak"]},
            )
            if plot_names
            else 0
        )
        pending_plans = (
            frappe.db.count(
                "Rencana Kegiatan", {"farm": ["in", farm_names], "status": "Rencana"}
            )
            if farm_names
            else 0
        )
        result.append(
            {
                "id": row["name"],
                "name": cstr(row["nama"]),
                "wilayah": cstr(row["wilayah"]),
                "ketua": row["ketua"],
                "status": cstr(row["status"]),
                "farms": len(farms),
                "plots": len(plots),
                "target": sum(int(plot["target_plants"] or 0) for plot in plots),
                "planted": int(planted),
                "pending_plans": int(pending_plans),
            }
        )

    return {"kelompok": result}


@frappe.whitelist()
def broadcast_plan(kelompok, activity_type, planned_date, notes=None, priority="Normal"):
    """Buat Rencana Kegiatan untuk semua petak dalam kelompok."""
    penyuluh = _resolve_penyuluh()
    if not frappe.db.exists(
        "Kelompok Tani", {"name": kelompok, "penyuluh": penyuluh["name"]}
    ):
        frappe.throw(
            "Kelompok tidak ditemukan untuk penyuluh ini.", frappe.PermissionError
        )
    if not activity_type or not frappe.db.exists("Farm Activity Type", activity_type):
        frappe.throw("Jenis kegiatan tidak valid.", frappe.ValidationError)
    try:
        planned = getdate(planned_date)
    except (TypeError, ValueError):
        frappe.throw("Tanggal rencana tidak valid.", frappe.ValidationError)

    created = 0
    for farm in frappe.get_all(
        "Farm", filters={"kelompok": kelompok}, fields=["name"], ignore_permissions=True
    ):
        for plot in frappe.get_all(
            "Farm Plot",
            filters={"farm": farm["name"]},
            fields=["name"],
            ignore_permissions=True,
        ):
            frappe.get_doc(
                {
                    "doctype": "Rencana Kegiatan",
                    "farm": farm["name"],
                    "farm_plot": plot["name"],
                    "activity_type": activity_type,
                    "planned_date": planned,
                    "status": "Rencana",
                    "priority": priority or "Normal",
                    "notes": notes or None,
                }
            ).insert(ignore_permissions=True)
            created += 1

    return {"created": created}