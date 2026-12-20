# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

"""API bantu untuk AG Field Officer (dipakai form/filter)."""

import frappe


@frappe.whitelist()
def field_officer_users():
	"""Daftar user dengan Role AG Field Officer (untuk filter report/desk)."""
	return frappe.get_all(
		"Has Role",
		filters={"role": "AG Field Officer", "parenttype": "User"},
		pluck="parent",
	)