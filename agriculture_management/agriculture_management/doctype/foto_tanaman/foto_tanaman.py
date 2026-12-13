# Copyright (c) 2026, PT Isavi Teknologi Utama and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
from agriculture_management.agriculture_management.validation import validate_coordinates


class FotoTanaman(Document):
	def validate(self):
		validate_coordinates(self)

