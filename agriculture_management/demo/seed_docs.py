# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

"""Siapkan halaman dokumentasi (Page Desk) Agriculture Management.

Jalankan:
    bench --site dev16.local execute agriculture_management.demo.seed_docs.run

Halaman adalah standard Page di `<module>/page/agriculture_docs/` yang dibuka
di `/desk/agriculture-docs`. Script & template dibaca `Page.load_assets()` saat
runtime, jadi tak perlu build. Web Page lama (route dokumentasi-agriculture)
dihapus agar tidak duplikat.
"""

import frappe

PAGE_NAME = "agriculture-docs"
OBSOLETE_WEB_ROUTE = "dokumentasi-agriculture"


def run():
	old = frappe.db.get_value("Web Page", {"route": OBSOLETE_WEB_ROUTE}, "name")
	if old:
		frappe.delete_doc("Web Page", old, force=True, ignore_permissions=True)

	if not frappe.db.exists("Page", PAGE_NAME):
		frappe.get_doc(
			{
				"doctype": "Page",
				"name": PAGE_NAME,
				"page_name": PAGE_NAME,
				"title": "Dokumentasi Agriculture Management",
				"module": "Agriculture Management",
				"standard": "Yes",
				"system_page": 0,
			}
		).insert(ignore_permissions=True)

	frappe.db.commit()
	print(f"Page dokumentasi siap di /desk/{PAGE_NAME}")