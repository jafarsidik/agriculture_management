# Paket API publik Geotag DAS.
#
# Frontend memanggil `/api/method/geotag_das.api.<modul>.<fungsi>`.
# Implementasi berada di dalam app `hse_qita` (app yang terpasang) agar Frappe
# dapat memuatnya; nama method publik dipertahankan lewat
# `override_whitelisted_methods` di `hse_qita/hooks.py`. Tidak ada app baru.