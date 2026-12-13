# Copyright (c) 2026, PT Isavi Teknologi Utama and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
from agriculture_management.rehab_das.validation import validate_boundary


class Petak(Document):
	def validate(self):
		validate_boundary(self)

