# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

from frappe.model.document import Document
from frappe.utils import getdate


class CropSeason(Document):
    def validate(self):
        if self.start_date:
            self.year = getdate(self.start_date).year