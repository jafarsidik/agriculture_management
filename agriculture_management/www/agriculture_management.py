import frappe

no_cache = 1


def get_context(context):
    # Redirect user yang belum login
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login?redirect-to=%2Fagriculture-management"
        raise frappe.Redirect
    context.boot = {
        "csrf_token": frappe.sessions.get_csrf_token(),
        "user": frappe.session.user,
    }
