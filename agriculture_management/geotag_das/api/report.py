"""Status job ekspor geospasial.

Ekspor Shapefile/File GDB/GeoPDF membutuhkan GDAL (`ogr2ogr`) yang **tidak**
terpasang di server ini. Endpoint ini tidak berpura-pura menghasilkan berkas:
job yang tidak dapat diproses ditandai `Gagal` dengan alasan yang jelas agar
operator tahu dependency yang harus dipasang.
"""

import frappe
from frappe.utils import cstr

from ._utils import gdal_available

EXPORT_FIELDS = (
    "name",
    "tipe",
    "sk_rehab_das",
    "periode",
    "status",
    "progress",
    "total",
    "pesan",
    "file_url",
)


def _serialize(doc):
    return {
        "job_id": doc.name,
        "status": doc.status,
        "progress": int(doc.progress or 0),
        "total": int(doc.total or 0),
        "pesan": cstr(doc.pesan) or None,
        "file_url": cstr(doc.file_url) or None,
    }


@frappe.whitelist()
def export_status(job_id):
    """Ambil/ubah status satu job ekspor.

    Job baru (`Menunggu`) dipindah ke `Diproses` lalu `Gagal` bila GDAL tidak
    tersedia. Job yang sudah final tidak diubah lagi (idempoten).
    """
    if not job_id or not frappe.db.exists("Export Job", job_id):
        frappe.throw(f"Job ekspor {job_id} tidak ditemukan.", frappe.DoesNotExistError)
    if not frappe.has_permission("Export Job", "read", doc=job_id):
        frappe.throw("Tidak punya akses membaca job ekspor.", frappe.PermissionError)

    doc = frappe.get_doc("Export Job", job_id)
    if doc.status in ("Selesai", "Gagal"):
        return _serialize(doc)

    # Pengguna read-only (mis. Konsultan) tetap boleh memantau status; mereka
    # hanya tidak boleh memajukan/mengubah job.
    if not frappe.has_permission("Export Job", "write", doc=job_id):
        return _serialize(doc)

    total = max(int(doc.total or 4), 1)
    progress = min(int(doc.progress or 0) + 1, total)
    doc.progress = progress

    if progress >= total:
        if gdal_available():
            # GDAL ada, tetapi pipeline ekspor belum diimplementasikan. Jangan
            # menandai selesai tanpa berkas nyata.
            doc.status = "Gagal"
            doc.pesan = (
                "Pipeline ekspor geospasial belum diimplementasikan. "
                "GDAL terdeteksi tetapi pembuatan Shapefile/GDB/GeoPDF belum aktif."
            )
        else:
            doc.status = "Gagal"
            doc.pesan = (
                "Ekspor Shapefile/File GDB/GeoPDF membutuhkan GDAL (ogr2ogr) "
                "yang belum terpasang di server ini."
            )
    else:
        doc.status = "Diproses"
        doc.pesan = "Memproses ekspor..."

    doc.save(ignore_permissions=True)
    return _serialize(doc)