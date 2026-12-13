import frappe

# Halaman peta publik read-only: boleh diakses tanpa login (guest), jadi
# sengaja tidak me-redirect. Tetap sediakan `boot` agar shell SPA memiliki
# csrf_token & user untuk panggilan API publik (`share.get_public_view`).
no_cache = 1


def get_context(context):
    context.boot = {
        "csrf_token": frappe.sessions.get_csrf_token(),
        "user": frappe.session.user,
    }
