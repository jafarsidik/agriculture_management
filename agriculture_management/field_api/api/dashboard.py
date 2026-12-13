"""Agregasi dashboard Rehab DAS dari DocType nyata.

Kurva S memakai **realisasi Kegiatan** yang tercatat (target & realisasi per
periode). Bila belum ada Kegiatan, seri realisasi dikosongkan — frontend
menampilkannya sebagai 0, bukan angka rekaan.
"""

import frappe
from frappe.utils import cstr, flt

from ._utils import rows


def _count(doctype, filters=None):
    return frappe.db.count(doctype, filters or None)


def _blok_names(sk_name):
    return [row.name for row in rows("Blok", ["name"], filters={"sk_rehab_das": sk_name})]


def _rencana(sk_doc):
    return [
        {
            "periode": cstr(row.periode),
            "target_kumulatif_tanaman": int(flt(row.target_kumulatif_tanaman)),
        }
        for row in (sk_doc.get("rencana_progres") or [])
    ]


def _kegiatan(sk_name):
    """Target/realisasi per periode dari DocType `Kegiatan` (data nyata)."""
    grouped = {}
    for row in rows(
        "Kegiatan",
        ["periode", "target", "realisasi"],
        filters={"sk_rehab_das": sk_name},
        order_by="periode asc, name asc",
    ):
        label = cstr(row.periode) or "Tanpa periode"
        bucket = grouped.setdefault(label, {"target": 0, "realisasi": 0})
        bucket["target"] += int(flt(row.target))
        bucket["realisasi"] += int(flt(row.realisasi))

    if not grouped:
        return []

    cumulative = []
    target_sum = 0
    realisasi_sum = 0
    for label in grouped:
        target_sum += grouped[label]["target"]
        realisasi_sum += grouped[label]["realisasi"]
        cumulative.append(
            {"periode": label, "target": target_sum, "realisasi": realisasi_sum}
        )
    return cumulative


def _s_curve(sk_name, rencana):
    kegiatan = _kegiatan(sk_name)
    if kegiatan:
        return {
            "periode": [item["periode"] for item in kegiatan],
            "rencana": [item["target"] for item in kegiatan],
            "realisasi": [item["realisasi"] for item in kegiatan],
        }
    return {
        "periode": [item["periode"] for item in rencana],
        "rencana": [item["target_kumulatif_tanaman"] for item in rencana],
        "realisasi": [],
    }


def _progress_for(sk_name):
    sk = frappe.get_doc("SK Rehab DAS", sk_name)
    rencana = _rencana(sk)
    blok_names = _blok_names(sk_name)

    tanaman_filter = {"sk_rehab_das": sk_name}
    disetujui = _count("Tanaman", {**tanaman_filter, "status_validasi": "Disetujui"})
    review = _count("Tanaman", {**tanaman_filter, "status_validasi": "Perlu Review"})
    ditolak = _count("Tanaman", {**tanaman_filter, "status_validasi": "Ditolak"})
    total = _count("Tanaman", tanaman_filter)
    target_total = (
        rencana[-1]["target_kumulatif_tanaman"] if rencana else total
    ) or total
    curve = _s_curve(sk_name, rencana)

    return {
        "doughnut": {
            "p0": disetujui,
            "p1": review,
            "p2": ditolak,
            "sisa_kewajiban": max(0, target_total - total),
            "serah_terima": 0,
        },
        "s_curve": curve,
        "ringkasan": {
            "luas_kewajiban": flt(sk.luas_kewajiban_ha),
            "jumlah_blok": len(blok_names),
            "jumlah_petak": _count("Petak", {"blok": ["in", blok_names]}) if blok_names else 0,
            "jumlah_tanaman": total,
            "jumlah_kegiatan": _count("Kegiatan", {"sk_rehab_das": sk_name}),
        },
        # Dipakai agregat overview agar tidak menebak dari panjang seri.
        "realisasi_total": (curve["realisasi"] or [0])[-1],
    }


@frappe.whitelist()
def get_progress(sk_rehab_das):
    if not frappe.db.exists("SK Rehab DAS", sk_rehab_das):
        frappe.throw(f"SK Rehab DAS {sk_rehab_das} tidak ditemukan.", frappe.DoesNotExistError)
    return _progress_for(sk_rehab_das)


@frappe.whitelist()
def get_overview():
    sk_docs = rows(
        "SK Rehab DAS",
        ["name", "nomor_sk", "nama_das", "provinsi", "status", "luas_kewajiban_ha"],
        order_by="nomor_sk asc",
    )
    items = [{"row": row, "progress": _progress_for(row.name)} for row in sk_docs]

    periods = sorted(
        {
            periode
            for item in items
            for periode in item["progress"]["s_curve"]["periode"]
        }
    )

    def sum_at(key):
        values = []
        for label in periods:
            total = 0
            for item in items:
                curve = item["progress"]["s_curve"]
                values_for_label = curve.get(key) or []
                if label in curve["periode"]:
                    index = curve["periode"].index(label)
                    if index < len(values_for_label):
                        total += values_for_label[index]
            values.append(total)
        return values

    def sum_doughnut(key):
        return sum(item["progress"]["doughnut"].get(key, 0) for item in items)

    def sum_ringkasan(key):
        return sum(item["progress"]["ringkasan"][key] for item in items)

    sk_rows = []
    for item in items:
        row = item["row"]
        curve = item["progress"]["s_curve"]
        target = curve["rencana"][-1] if curve["rencana"] else 0
        realisasi = item["progress"]["realisasi_total"]
        sk_rows.append(
            {
                "name": row.name,
                "nomor_sk": row.nomor_sk,
                "nama_das": row.nama_das,
                "provinsi": row.provinsi,
                "status": row.status,
                "luas_kewajiban_ha": flt(row.luas_kewajiban_ha),
                "target_tanaman": target,
                "realisasi_tanaman": realisasi,
                "persen_realisasi": round((realisasi / target) * 100) if target else 0,
            }
        )

    target_total = sum(row["target_tanaman"] for row in sk_rows)
    realisasi_total = sum(row["realisasi_tanaman"] for row in sk_rows)

    return {
        "ringkasan": {
            "jumlah_sk": len(sk_rows),
            "luas_kewajiban_ha": sum_ringkasan("luas_kewajiban"),
            "jumlah_blok": sum_ringkasan("jumlah_blok"),
            "jumlah_petak": sum_ringkasan("jumlah_petak"),
            "jumlah_tanaman": sum_ringkasan("jumlah_tanaman"),
            "jumlah_kegiatan": sum_ringkasan("jumlah_kegiatan"),
            "target_tanaman": target_total,
            "realisasi_tanaman": realisasi_total,
            "persen_realisasi": round((realisasi_total / target_total) * 100)
            if target_total
            else 0,
        },
        "doughnut": {
            "p0": sum_doughnut("p0"),
            "p1": sum_doughnut("p1"),
            "p2": sum_doughnut("p2"),
            "sisa_kewajiban": sum_doughnut("sisa_kewajiban"),
            "serah_terima": sum_doughnut("serah_terima"),
        },
        "s_curve": {
            "periode": periods,
            "rencana": sum_at("rencana"),
            "realisasi": sum_at("realisasi"),
        },
        "sk": sk_rows,
    }