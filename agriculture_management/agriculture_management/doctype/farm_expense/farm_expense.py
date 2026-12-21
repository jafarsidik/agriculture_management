# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

from frappe.model.document import Document
from frappe.utils import flt


class FarmExpense(Document):
	def validate(self):
		self.grand_total = flt(self.amount) + flt(self.tax)
