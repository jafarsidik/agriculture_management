# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

"""Sinkronkan dokumen desk app-level (Dock) dari JSON ke DB.

Dok `Dock` berada di `<app>/dock/<name>/<name>.json` (app-level), sehingga
`bench reload-doc` (yang membaca folder modul) tidak menemukannya. Fungsi ini
menghapus lalu membuat ulang dari JSON agar perubahan langsung berlaku.

Jalankan:
    bench --site dev16.local execute agriculture_management.demo.desk_sync.run
"""

import json

import frappe

DOCK_NAME = "agriculture_management"


def run():
	path = frappe.get_app_path(
		"agriculture_management", "dock", DOCK_NAME, f"{DOCK_NAME}.json"
	)
	with open(path, encoding="utf-8") as handle:
		data = json.load(handle)

	if frappe.db.exists("Dock", data["name"]):
		frappe.delete_doc("Dock", data["name"], force=True, ignore_permissions=True)
	frappe.get_doc(data).insert(ignore_permissions=True)
	frappe.db.commit()
	print("Dock disinkronkan:", data["name"], [item.get("title") for item in data["items"]])