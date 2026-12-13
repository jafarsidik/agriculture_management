# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Konsolidasi Rehab DAS -> Agriculture Management (idempoten).

Menjamin fixture runtime yang dibutuhkan login perangkat mobile ada: ``OAuth
Client`` "Geotag DAS Mobile". Pemetaan skema (Farm/Farm Plot/Crop/Plant Geotag/
Perizinan) sudah menjadi doctype native, dan doctype Rehab yang tak dipakai sudah
dihapus lewat migrasi doctype, sehingga patch ini hanya menyentuh fixture.
"""

import frappe

OAUTH_CLIENT_APP = "Geotag DAS Mobile"


def _ensure_oauth_client():
	if frappe.db.exists("OAuth Client", {"app_name": OAUTH_CLIENT_APP}):
		return
	frappe.get_doc(
		{
			"doctype": "OAuth Client",
			"app_name": OAUTH_CLIENT_APP,
			"scopes": "all",
			"grant_type": "Authorization Code",
			"response_type": "Code",
			"default_redirect_uri": "https://localhost",
			"skip_authorization": 1,
		}
	).insert(ignore_permissions=True)


def execute():
	_ensure_oauth_client()