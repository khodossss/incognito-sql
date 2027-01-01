"""What the audit log keeps of a query's text."""

from enum import StrEnum


class AuditSql(StrEnum):
    """How much of a query's SQL its log line holds.

    none: no SQL; redacted: its shape, with no literal and no alias as typed; full: the
    SQL as typed, but for the literals compared with an identifier.
    """

    NONE = "none"
    REDACTED = "redacted"
    FULL = "full"


FULL_WARNING = (
    "warning: audit_sql is full: the audit log keeps literals and aliases as typed, names and "
    "phone numbers among them, in plain text. Treat the log as personal data, or remove "
    "`audit_sql` from the config"
)
