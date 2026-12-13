# Perizinan / Legal Register
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond={}
    if filters.get("jenis"): cond["jenis"]=filters["jenis"]
    rows=frappe.get_all("Perizinan", filters=cond, fields=["name","nomor_sk","tanggal_sk","jenis","entitas","luas_ha","keterangan"], order_by="tanggal_sk desc")
    return get_columns(), rows

def get_columns():
    return [
        {"label":_("Nomor SK"),"fieldname":"nomor_sk","fieldtype":"Data","width":180},
        {"label":_("Tanggal"),"fieldname":"tanggal_sk","fieldtype":"Date","width":110},
        {"label":_("Jenis"),"fieldname":"jenis","fieldtype":"Data","width":200},
        {"label":_("Entitas"),"fieldname":"entitas","fieldtype":"Data","width":170},
        {"label":_("Luas (Ha)"),"fieldname":"luas_ha","fieldtype":"Float","width":100},
        {"label":_("Keterangan"),"fieldname":"keterangan","fieldtype":"Data","width":200},
    ]
