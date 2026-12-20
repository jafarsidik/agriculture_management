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

SETTINGS_DOCTYPE = "Agriculture Settings"
QUEUE = "Integration Queue"
LOG = "Integration Log"
REFERENCE = "External Reference Mapping"
CONFIG = "Integration Configuration"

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
    query Integration Configuration. Invalidated when a rule is saved.
    """
    cached = None
    try:
        cached = frappe.cache.get_value(AUTOMATIC_SOURCES_KEY)
    except Exception:  # noqa: BLE001
        cached = None
    if cached is not None:
        return set(cached)
    rows = frappe.get_all(
        CONFIG, filters={"execution_mode": "Automatic"}, pluck="source_doctype"
    )
    sources = set(rows)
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
    configs = frappe.get_all(
        CONFIG,
        filters={
            "source_doctype": doc.doctype,
            "trigger_event": trigger,
            "execution_mode": "Automatic",
        },
        pluck="name",
    )
    for name in configs:
        provider = frappe.db.get_value(CONFIG, name, "integration_provider")
        if provider == "ERPNext" and not safe_get(settings, "enable_erpnext_integration"):
            continue
        if provider == "GreenCore" and not safe_get(settings, "enable_greencore_integration"):
            continue
        enqueue(name, doc.doctype, doc.name, "Automatic")


# --- queue ------------------------------------------------------------------


def idempotency_key(config_name, source_doctype, source_name, operation):
    raw = f"{config_name}|{source_doctype}|{source_name}|{operation}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def enqueue(config_name, source_doctype, source_name, execution_type, operation="Create"):
    key = idempotency_key(config_name, source_doctype, source_name, operation)
    existing = frappe.db.exists(
        QUEUE, {"idempotency_key": key, "status": ["in", ["Queued", "Processing", "Success"]]}
    )
    if existing:
        return existing

    queue = frappe.get_doc(
        {
            "doctype": QUEUE,
            "integration_configuration": config_name,
            "provider": frappe.db.get_value(CONFIG, config_name, "integration_provider"),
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

    config = frappe.get_doc(CONFIG, queue.integration_configuration)
    source_doc = frappe.get_doc(queue.source_doctype, queue.source_document)

    try:
        reference = get_reference(queue.source_doctype, queue.source_document, config.get("integration_provider"), config.name)
        if reference and reference.get("target_document"):
            queue.status = "Success"
            queue.completed_at = now_datetime()
            queue.save(ignore_permissions=True)
            log_event(
                config.name, queue.execution_type, "Skipped",
                queue.source_doctype, queue.source_document,
                target_doctype=reference.get("target_doctype"),
                target_document=reference.get("target_document"),
                correlation_id=queue.idempotency_key,
            )
            return

        adapter = providers.get(config.get("integration_provider"))
        target_doctype, target_name = adapter.execute(config, source_doc, get_settings())

        upsert_reference(
            queue.source_doctype, queue.source_document,
            config.get("integration_provider"), target_doctype, target_name, config.name,
        )
        queue.status = "Success"
        queue.error_message = None
        queue.completed_at = now_datetime()
        queue.save(ignore_permissions=True)
        config.db_set("last_sync", now_datetime())
        config.db_set("status", "Active")
        log_event(
            config.name, queue.execution_type, "Success",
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
    config.db_set("status", "Error")
    log_event(
        config.name, queue.execution_type, "Failed",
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
        ["name", "target_doctype", "target_document"],
        as_dict=True,
    )


def upsert_reference(source_doctype, source_document, target_system, target_doctype, target_document, config_name=None):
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
    frappe.get_doc(
        {
            "doctype": LOG,
            "integration_configuration": config_name,
            "provider": frappe.db.get_value(CONFIG, config_name, "integration_provider"),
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
    config = frappe.get_doc(CONFIG, config_name)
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
    """Scheduler: enqueue source documents modified since the rule's last sync."""
    rules = frappe.get_all(
        CONFIG,
        filters={"enabled": 1, "execution_mode": "Scheduled"},
        fields=["name", "source_doctype", "last_sync"],
    )
    for rule in rules:
        filters = {}
        if rule.last_sync:
            filters["modified"] = [">", rule.last_sync]
        docs = frappe.get_all(
            rule.source_doctype, filters=filters, pluck="name", limit=200, ignore_permissions=True
        )
        for name in docs:
            enqueue(rule.name, rule.source_doctype, name, "Scheduled")