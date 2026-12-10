"""Shared Python constants for enum-like varchar columns and PostgreSQL CHECK constraints."""

USER_ROLES: tuple[str, ...] = ("user", "admin")
THEMES: tuple[str, ...] = ("light", "dark", "system")
DIFFICULTIES: tuple[str, ...] = ("easy", "medium", "hard")

SUBMISSION_STATUSES: tuple[str, ...] = (
    "pending",
    "running",
    "completed",
    "system_error",
)

SUBMISSION_VERDICTS: tuple[str, ...] = (
    "accepted",
    "wrong_answer",
    "time_limit_exceeded",
    "memory_limit_exceeded",
    "runtime_error",
    "compilation_error",
)

CONTEST_TYPES: tuple[str, ...] = ("scheduled", "anytime")
APTITUDE_MODES: tuple[str, ...] = ("timed", "untimed")


def sql_in(values: tuple[str, ...]) -> str:
    """Format a tuple of literal strings into a SQL IN (...) list."""
    quoted = ", ".join(f"'{v}'" for v in values)
    return f"({quoted})"
