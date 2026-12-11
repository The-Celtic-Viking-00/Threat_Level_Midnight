"""Allowlist of UDM field paths that module content may reference.

Why an allowlist: a typo such as ``target.proces.command_line`` would teach the
wrong field name. Every path a module lists must appear here, so a new field is
a deliberate, reviewed addition. Paths follow the public UDM field list; confirm
new ones there before adding them.
"""

from __future__ import annotations

# Noun fields (principal, target, src, observer, intermediary, about) share one shape.
_NOUN_SUFFIXES: frozenset[str] = frozenset(
    {
        "hostname",
        "ip",
        "port",
        "mac",
        "asset_id",
        "user.userid",
        "user.user_display_name",
        "user.email_addresses",
        "process.pid",
        "process.product_specific_process_id",
        "process.command_line",
        "process.file.full_path",
        "process.file.sha256",
        "process.parent_process.file.full_path",
        "file.full_path",
        "file.sha256",
        "registry.registry_key",
        "registry.registry_value_name",
        "registry.registry_value_data",
        "url",
        "domain.name",
        "resource.name",
        "resource.resource_type",
        "cloud.environment",
    }
)
_NOUNS: tuple[str, ...] = ("principal", "target", "src", "observer", "intermediary", "about")

_OTHER: frozenset[str] = frozenset(
    {
        "metadata.event_type",
        "metadata.event_timestamp",
        "metadata.ingested_timestamp",
        "metadata.log_type",
        "metadata.vendor_name",
        "metadata.product_name",
        "metadata.product_event_type",
        "metadata.description",
        "metadata.id",
        "network.ip_protocol",
        "network.application_protocol",
        "network.direction",
        "network.sent_bytes",
        "network.received_bytes",
        "network.dns.questions.name",
        "network.dns.answers.data",
        "network.http.method",
        "network.http.user_agent",
        "network.http.response_code",
        "network.http.referral_url",
        "network.tls.client.server_name",
        "security_result.action",
        "security_result.severity",
        "security_result.category",
        "security_result.rule_name",
        "security_result.summary",
        "security_result.description",
        "extensions.auth.mechanism",
        "extensions.auth.type",
        "additional.fields",
    }
)

UDM_FIELDS: frozenset[str] = _OTHER | frozenset(
    f"{noun}.{suffix}" for noun in _NOUNS for suffix in _NOUN_SUFFIXES
)

# Values allowed after `metadata.event_type =` (UDM enums are UPPERCASE).
EVENT_TYPES: frozenset[str] = frozenset(
    {
        "PROCESS_LAUNCH",
        "PROCESS_TERMINATION",
        "PROCESS_OPEN",
        "PROCESS_INJECTION",
        "NETWORK_CONNECTION",
        "NETWORK_DNS",
        "NETWORK_HTTP",
        "USER_LOGIN",
        "USER_LOGOUT",
        "USER_CREATION",
        "USER_CHANGE_PERMISSIONS",
        "GROUP_MODIFICATION",
        "FILE_CREATION",
        "FILE_MODIFICATION",
        "FILE_DELETION",
        "FILE_READ",
        "REGISTRY_CREATION",
        "REGISTRY_MODIFICATION",
        "REGISTRY_DELETION",
        "SCHEDULED_TASK_CREATION",
        "SERVICE_CREATION",
        "SERVICE_MODIFICATION",
        "SYSTEM_AUDIT_LOG_WIPE",
        "SCAN_HOST",
        "STATUS_UPDATE",
        "GENERIC_EVENT",
    }
)
