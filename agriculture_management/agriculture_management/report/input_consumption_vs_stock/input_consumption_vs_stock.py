# Input Consumption vs Stock
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond=[]; params={}
    if filters.get("farm"): cond.append("b.farm = %(farm)s"); params["farm"]=filters["farm"]
    rows=frappe.db.sql("""
        SELECT b.farm, b.input_item, b.current_stock,
          (SELECT IFNULL(SUM(r.quantity),0) FROM `tabInput Stock Record` r WHERE r.farm=b.farm AND r.input_item=b.input_item AND r.transaction_type LIKE 'In%%') AS total_in,
          (SELECT IFNULL(SUM(r.quantity),0) FROM `tabInput Stock Record` r WHERE r.farm=b.farm AND r.input_item=b.input_item AND r.transaction_type LIKE 'Out%%') AS total_out
        FROM `tabInput Stock Balance` b
        WHERE """+(" AND ".join(cond) or "1=1")+"""
        ORDER BY b.farm, b.input_item
    """, params, as_dict=True)
    return get_columns(), rows

def get_columns():
    return [
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":160},
        {"label":_("Item"),"fieldname":"input_item","fieldtype":"Link","options":"Farm Input","width":160},
        {"label":_("Current Stock"),"fieldname":"current_stock","fieldtype":"Float","width":120},
        {"label":_("Total In"),"fieldname":"total_in","fieldtype":"Float","width":100},
        {"label":_("Total Out"),"fieldname":"total_out","fieldtype":"Float","width":100},
    ]
