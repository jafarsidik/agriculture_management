"""Integration execution engine.

Server-side only. Event-driven (document events) and manual/scheduled, non-blocking
(frappe.enqueue), idempotent (queue key + external reference), with retry and logging.
The engine never blocks a document submit waiting on an external system.

Robustness: every Settings/Configuration read uses `safe_get` so a missing field
(e.g. during `bench migrate`, before the new fields are in the DocType meta) never
raises AttributeError; `on_document_event` also short-circuits while migrating.
"""

import hashlib

import frappe
from frappe.utils import add_to_date, now_datetime

from . import providers
from .mapping import parse_json, safe_get
from .rules import automatic_rules, get_rule, get_rules

SETTINGS_DOCTYPE = "Agriculture Settings"
QUEUE = "Integration Queue"
LOG = "Integration Log"
REFERENCE = "External Reference Mapping"

EVENT_TRIGGERS = {
    "after_insert": "On Create",
    "on_update": "On Update",
    "on_submit": "On Submit",
    "on_cancel": "On Cancel",
}

AUTOMATIC_SOURCES_KEY = "agri:integration:automatic_sources"


def _automatic_sources():
    """Cached set of source DocTypes that have at least one Automatic rule.

    `doc_events("*")` fires for every doctype; without this cache each save would
    query the built-in rule registry.
    """
    cached = None
    try:
        cached = frappe.cache.get_value(AUTOMATIC_SOURCES_KEY)
    except Exception:  # noqa: BLE001
        cached = None
    if cached is not None:
        return set(cached)
    sources = {rule["source_doctype"] for rule in automatic_rules()}
    try:
        frappe.cache.set_value(AUTOMATIC_SOURCES_KEY, list(sources), expires_in_sec=300)
    except Exception:  # noqa: BLE001
        pass
    return sources


def invalidate_sources_cache():
    try:
        frappe.cache.delete_value(AUTOMATIC_SOURCES_KEY)
    except Exception:  # noqa: BLE001
        pass


def get_settings():
    return frappe.get_single(SETTINGS_DOCTYPE)


def _migrating():
    for flag in ("in_migrate", "in_install", "in_patch", "in_setup_wizard"):
        if getattr(frappe.flags, flag, False):
            return True
    return False


def set_source_sync_status(doctype, name, status, target=None, message=None):
    """Tulis status integrasi ERPNext pada dokumen sumber (bila field tersedia)."""
    try:
        meta = frappe.get_meta(doctype)
    except Exception:
        return
    if not meta.has_field("erpnext_sync_status"):
        return
    values = {"erpnext_sync_status": status}
    if meta.has_field("erpnext_sync_time"):
        values["erpnext_sync_time"] = now_datetime() if status != "Belum Terkirim" else None
    if target is not None and meta.has_field("erpnext_target"):
        values["erpnext_target"] = target
    if message is not None and meta.has_field("erpnext_sync_message"):
        values["erpnext_sync_message"] = (message or "")[:2000]
    try:
        frappe.db.set_value(doctype, name, values, update_modified=False)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "set_source_sync_status failed")


def source_hash_of(doc):
    """Hash isi dokumen sumber tanpa field status sync (untuk deteksi perubahan)."""
    data = doc.as_dict()
    for field in (
        "erpnext_sync_status", "erpnext_sync_time", "erpnext_target",
        "erpnext_sync_message", "modified", "modified_by", "creation", "owner",
    ):
        data.pop(field, None)
    return hashlib.sha1(frappe.as_json(data, indent=None).encode("utf-8")).hexdigest()


# --- events -----------------------------------------------------------------


def on_document_event(doc, method=None):
    """doc_events("*") entry point. Cheap early-returns before any query."""
    if _migrating():
        return
    settings = get_settings()
    trigger = EVENT_TRIGGERS.get(method)
    if not trigger:
        return
    if doc.doctype not in _automatic_sources():
        return
    for rule in automatic_rules(doc.doctype, trigger):
        provider = rule.get("integration_provider")
        if provider == "ERPNext" and not safe_get(settings, "enable_erpnext_integration"):
            continue
        if provider == "GreenCore" and not safe_get(settings, "enable_greencore_integration"):
            continue
        enqueue(rule["integration_name"], doc.doctype, doc.name, "Automatic")


# --- queue ------------------------------------------------------------------


def idempotency_key(config_name, source_doctype, source_name, operation, source_hash=None):
    raw = f"{config_name}|{source_doctype}|{source_name}|{operation}"
    if source_hash:
        raw += f"|{source_hash}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def enqueue(config_name, source_doctype, source_name, execution_type, operation="Create", source_hash=None):
    if operation == "Update" and not source_hash:
        try:
            source_hash = source_hash_of(frappe.get_doc(source_doctype, source_name))
        except Exception:
            source_hash = None
    key = idempotency_key(config_name, source_doctype, source_name, operation, source_hash)
    existing = frappe.db.exists(
        QUEUE, {"idempotency_key": key, "status": ["in", ["Queued", "Processing", "Success"]]}
    )
    if existing:
        return existing

    rule = get_rule(config_name) or {}
    queue = frappe.get_doc(
        {
            "doctype": QUEUE,
            "integration_configuration": config_name,
            "provider": rule.get("integration_provider"),
            "operation": operation,
            "execution_type": execution_type,
            "status": "Queued",
            "source_doctype": source_doctype,
            "source_document": source_name,
            "idempotency_key": key,
            "scheduled_at": now_datetime(),
        }
    )
    queue.insert(ignore_permissions=True)
    set_source_sync_status(source_doctype, source_name, "Menunggu", message="")
    frappe.enqueue(
        "agriculture_management.agriculture_integration.engine.process_queue_item",
        queue="long",
        queue_name=queue.name,
        enqueue_after_commit=True,
    )
    log_event(config_name, execution_type, "Queued", source_doctype, source_name, correlation_id=key)
    return queue.name


def process_queue_item(queue_name):
    queue = frappe.get_doc(QUEUE, queue_name)
    if queue.status in ("Success", "Dead"):
        return
    queue.status = "Processing"
    queue.save(ignore_permissions=True)
    frappe.db.commit()

    config = get_rule(queue.integration_configuration)
    if not config:
        queue.status = "Dead"
        queue.error_message = f"Rule integrasi tidak ditemukan: {queue.integration_configuration}"
        queue.save(ignore_permissions=True)
        set_source_sync_status(queue.source_doctype, queue.source_document, "Gagal", message=queue.error_message)
        return
    config_name = queue.integration_configuration
    source_doc = frappe.get_doc(queue.source_doctype, queue.source_document)

    try:
        adapter = providers.get(config.get("integration_provider"))
        source_hash = source_hash_of(source_doc)
        reference = get_reference(
            queue.source_doctype, queue.source_document,
            config.get("integration_provider"), config_name,
        )
        target_doctype = None
        target_name = None
        updated = False

        if reference and reference.get("target_document"):
            existing_doctype = reference.get("target_doctype") or config.get("target_doctype")
            existing_name = reference.get("target_document")
            if frappe.db.exists(existing_doctype, existing_name):
                target_docstatus = frappe.db.get_value(existing_doctype, existing_name, "docstatus")
                if target_docstatus and int(target_docstatus) != 0:
                    raise frappe.ValidationError(
                        f"Dokumen ERPNext {existing_doctype} {existing_name} sudah submitted. "
                        "Batalkan/amend manual dulu; sistem tidak membuat duplikat."
                    )
                if (
                    reference.get("source_hash") == source_hash
                    and queue.operation != "Update"
                ):
                    target_doctype, target_name = existing_doctype, existing_name
                    queue.status = "Success"
                    queue.completed_at = now_datetime()
                    queue.save(ignore_permissions=True)
                    set_source_sync_status(
                        queue.source_doctype, queue.source_document, "Terkirim",
                        target=target_name, message="",
                    )
                    log_event(
                        config_name, queue.execution_type, "Skipped",
                        queue.source_doctype, queue.source_document,
                        target_doctype=target_doctype, target_document=target_name,
                        correlation_id=queue.idempotency_key,
                    )
                    return
                target_doctype, target_name = adapter.update(
                    config, source_doc, get_settings(), existing_name
                )
                updated = True

        if not target_name:
            target_doctype, target_name = adapter.execute(config, source_doc, get_settings())

        upsert_reference(
            queue.source_doctype, queue.source_document,
            config.get("integration_provider"), target_doctype, target_name,
            config_name, source_hash=source_hash,
        )
        queue.status = "Success"
        queue.error_message = None
        queue.completed_at = now_datetime()
        queue.save(ignore_permissions=True)
        set_source_sync_status(
            queue.source_doctype, queue.source_document, "Terkirim",
            target=target_name, message="",
        )
        log_event(
            config_name, queue.execution_type, "Success",
            queue.source_doctype, queue.source_document,
            target_doctype=target_doctype, target_document=target_name,
            correlation_id=queue.idempotency_key,
        )
    except Exception as error:  # noqa: BLE001 — record every failure, never raise
        _handle_failure(queue, config, error)


def _handle_failure(queue, config, error):
    settings = get_settings()
    queue.retry_count = (queue.retry_count or 0) + 1
    queue.error_message = str(error)[:2000]
    max_retries = safe_get(settings, "max_retry_attempts") or 3
    if safe_get(settings, "enable_auto_retry", True) and queue.retry_count < max_retries:
        queue.status = "Queued"
        queue.scheduled_at = add_to_date(now_datetime(), minutes=safe_get(settings, "retry_interval") or 15)
    else:
        queue.status = "Dead"
    queue.save(ignore_permissions=True)
    set_source_sync_status(
        queue.source_doctype, queue.source_document, "Gagal",
        message=str(error)[:2000],
    )
    log_event(
        queue.integration_configuration, queue.execution_type, "Failed",
        queue.source_doctype, queue.source_document, error=str(error),
        retry_count=queue.retry_count, correlation_id=queue.idempotency_key,
    )
    if safe_get(settings, "notify_on_failure"):
        _notify(config, queue, error)


# --- references & logs ------------------------------------------------------


def get_reference(source_doctype, source_document, target_system, config_name=None):
    filters = {
        "source_system": "Agriculture Management",
        "source_doctype": source_doctype,
        "source_document": source_document,
        "target_system": target_system,
    }
    if config_name:
        filters["integration_configuration"] = config_name
    return frappe.db.get_value(
        REFERENCE,
        filters,
        ["name", "target_doctype", "target_document", "source_hash"],
        as_dict=True,
    )


def upsert_reference(source_doctype, source_document, target_system, target_doctype, target_document, config_name=None, source_hash=None):
    filters = {
        "source_system": "Agriculture Management",
        "source_doctype": source_doctype,
        "source_document": source_document,
        "target_system": target_system,
    }
    if config_name:
        filters["integration_configuration"] = config_name
    name = frappe.db.get_value(REFERENCE, filters, "name")
    values = {
        "integration_configuration": config_name,
        "target_doctype": target_doctype,
        "target_document": target_document,
        "external_id": target_document,
        "synchronization_status": "In Sync",
        "last_synced_at": now_datetime(),
        "source_hash": source_hash,
        "source_modified": frappe.db.get_value(source_doctype, source_document, "modified"),
    }
    if name:
        frappe.db.set_value(REFERENCE, name, values)
    else:
        frappe.get_doc(
            {
                "doctype": REFERENCE,
                "source_system": "Agriculture Management",
                "source_doctype": source_doctype,
                "source_document": source_document,
                "target_system": target_system,
                **values,
            }
        ).insert(ignore_permissions=True)


def log_event(config_name, execution_type, status, source_doctype, source_document,
              target_doctype=None, target_document=None, error=None, retry_count=0,
              correlation_id=None):
    if not safe_get(get_settings(), "enable_integration_logging", 1):
        return
    rule = get_rule(config_name) or {}
    frappe.get_doc(
        {
            "doctype": LOG,
            "integration_configuration": config_name,
            "provider": rule.get("integration_provider"),
            "execution_type": execution_type,
            "execution_status": status,
            "source_doctype": source_doctype,
            "source_document": source_document,
            "target_doctype": target_doctype,
            "target_document": target_document,
            "error_message": error,
            "retry_count": retry_count,
            "correlation_id": correlation_id,
            "execution_timestamp": now_datetime(),
        }
    ).insert(ignore_permissions=True)


def _notify(config, queue, error):
    settings = get_settings()
    users = [u.strip() for u in (safe_get(settings, "integration_notification_users") or "").split(",") if u.strip()]
    subject = f"Integrasi {config.get('integration_provider')} gagal: {config.get('integration_name')}"
    content = f"Dokumen {queue.source_doctype} {queue.source_document} gagal disinkron.\nError: {error}"
    for user in users:
        try:
            frappe.get_doc(
                {
                    "doctype": "Notification Log",
                    "for_user": user,
                    "type": "Alert",
                    "subject": subject,
                    "email_content": content,
                    "document_type": config.get("source_doctype"),
                    "document_name": queue.source_document,
                }
            ).insert(ignore_permissions=True)
        except Exception:  # noqa: BLE001
            frappe.log_error(frappe.get_traceback(), "Integration notify failed")


# --- manual / scheduled / retry ---------------------------------------------


def run_manual(config_name, source_document):
    config = get_rule(config_name)
    if not config:
        frappe.throw(f"Rule integrasi tidak ditemukan: {config_name}")
    return enqueue(config_name, config.get("source_doctype"), source_document, "Manual")


def process_due_queue():
    """Scheduler: (re)enqueue Queued items whose scheduled_at is due."""
    names = frappe.get_all(
        QUEUE,
        filters={"status": "Queued", "scheduled_at": ["<=", now_datetime()]},
        pluck="name",
        limit=100,
    )
    for name in names:
        frappe.enqueue(
            "agriculture_management.agriculture_integration.engine.process_queue_item",
            queue="long",
            queue_name=name,
        )


def retry_failed():
    """Re-queue Dead/Failed items (used by scheduler and the dashboard button)."""
    names = frappe.get_all(QUEUE, filters={"status": ["in", ["Failed", "Dead"]]}, pluck="name", limit=200)
    for name in names:
        frappe.db.set_value(QUEUE, name, {"status": "Queued", "scheduled_at": now_datetime()})
        frappe.enqueue(
            "agriculture_management.agriculture_integration.engine.process_queue_item",
            queue="long",
            queue_name=name,
        )
    return len(names)


def run_scheduled_rules():
    """Scheduler: enqueue source documents modified since last successful sync."""
    for rule in get_rules():
        if rule.get("execution_mode") != "Scheduled":
            continue
        last_sync = frappe.db.sql(
            """select max(execution_timestamp) from `tabIntegration Log`
               where integration_configuration=%s and execution_status='Success'""",
            rule["integration_name"],
        )[0][0]
        filters = {"modified": [">", last_sync]} if last_sync else {}
        docs = frappe.get_all(
            rule["source_doctype"],
            filters=filters,
            pluck="name",
            limit=200,
            ignore_permissions=True,
        )
        for name in docs:
            enqueue(rule["integration_name"], rule["source_doctype"], name, "Scheduled")
