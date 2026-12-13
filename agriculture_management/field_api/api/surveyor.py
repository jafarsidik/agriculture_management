"""Aksi surveyor/device dari halaman web (tanpa membuat auth baru)."""

import frappe


@frappe.whitelist()
def decide_device(device_id, aksi, alasan=None):
    """Setujui/tolak/blokir device surveyor. `device_id` boleh name atau device_id."""
    if not frappe.has_permission("Device", "write"):
        frappe.throw("Tidak punya akses mengubah device.", frappe.PermissionError)
    if aksi not in ("setujui", "blokir", "tolak"):
        frappe.throw(f"Aksi device tidak dikenal: {aksi}", frappe.ValidationError)

    rows = frappe.get_list(
        "Device",
        filters={"device_id": device_id},
        fields=["name"],
        limit_page_length=1,
    )
    name = rows[0].name if rows else None
    if not name and frappe.db.exists("Device", device_id):
        name = device_id
    if not name:
        frappe.throw(f"Device {device_id} tidak ditemukan.", frappe.DoesNotExistError)

    doc = frappe.get_doc("Device", name)
    if aksi == "setujui":
        doc.status = "approved"
        doc.reason = ""
        # Ikat Surveyor.device_id agar get_bundle/upload_photo mengenali device ini
        # meski admin menyetujui dari desk tanpa mengisi field di Surveyor.
        if doc.surveyor:
            frappe.db.set_value("Surveyor", doc.surveyor, "device_id", doc.device_id)
    elif aksi == "tolak":
        doc.status = "rejected"
        doc.reason = (alasan or "").strip()
    else:
        doc.status = "blocked"
        if alasan:
            doc.reason = alasan.strip()
    doc.save()
    return doc.as_dict()