import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

_SENSITIVE_KEYWORDS = (
    "password",
    "secret",
    "token",
    "authorization",
    "cookie",
    "api_key",
    "database_url",
)
_DSN_CREDENTIALS_RE = re.compile(r"([a-zA-Z0-9+_-]+://)([^:@/\s]+):([^@/\s]+)@")


def sanitize_message(message: str) -> str:
    """Redact credentials embedded in URLs/DSNs."""
    return _DSN_CREDENTIALS_RE.sub(r"\1***:***@", message)


def redact_mapping(data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a mapping with sensitive fields masked."""
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        lowered = key.lower()
        if any(word in lowered for word in _SENSITIVE_KEYWORDS):
            sanitized[key] = "***REDACTED***"
        elif isinstance(value, dict):
            sanitized[key] = redact_mapping(value)
        elif isinstance(value, str):
            sanitized[key] = sanitize_message(value)
        else:
            sanitized[key] = value
    return sanitized


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON without leaking secrets or DSNs."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": sanitize_message(record.getMessage()),
        }
        extra_context = getattr(record, "context", None)
        if isinstance(extra_context, dict):
            payload["context"] = redact_mapping(extra_context)
        if record.exc_info:
            payload["exception"] = record.exc_info[0].__name__ if record.exc_info[0] else "Error"
        return json.dumps(payload, default=str)


def configure_logging(environment: str = "development") -> None:
    """Configure root logging with structured secret-safe output."""
    level = logging.DEBUG if environment == "development" else logging.INFO
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredJsonFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(level)

    # Keep SQLAlchemy from echoing raw bound parameters or connection strings
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
