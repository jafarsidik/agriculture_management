# Surveyor Productivity & Coverage
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond=[]; params={}
    if filters.get("surveyor"): cond.append("ss.surveyor = %(surveyor)s"); params["surveyor"]=filters["surveyor"]
    if filters.get("from_date"): cond.append("ss.tanggal >= %(from_date)s"); params["from_date"]=filters["from_date"]
    if filters.get("to_date"): cond.append("ss.tanggal <= %(to_date)s"); params["to_date"]=filters["to_date"]
    rows=frappe.db.sql("""
        SELECT ss.surveyor, COUNT(*) AS sessions, SUM(ss.jarak_km) AS distance_km, SUM(ss.durasi_menit) AS duration_minutes, SUM(ss.jumlah_titik) AS points
        FROM `tabSesi Surveyor` ss WHERE """+(" AND ".join(cond) or "1=1")+"""
        GROUP BY ss.surveyor ORDER BY distance_km DESC
    """, params, as_dict=True)
    return get_columns(), rows, None, get_chart(rows)

def get_columns():
    return [
        {"label":_("Surveyor"),"fieldname":"surveyor","fieldtype":"Link","options":"Surveyor","width":170},
        {"label":_("Sessions"),"fieldname":"sessions","fieldtype":"Int","width":90},
        {"label":_("Distance (km)"),"fieldname":"distance_km","fieldtype":"Float","width":110},
        {"label":_("Duration (min)"),"fieldname":"duration_minutes","fieldtype":"Int","width":120},
        {"label":_("Points"),"fieldname":"points","fieldtype":"Int","width":90},
    ]

def get_chart(rows):
    if not rows: return None
    return {"data":{"labels":[r.surveyor for r in rows],"datasets":[{"name":_("Distance (km)"),"values":[r.distance_km or 0 for r in rows]}]},"type":"bar","colors":["#16a34a"],"height":300}
