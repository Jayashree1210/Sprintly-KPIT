"""Shared request-validation helpers."""


def required_text(value: str) -> str:
    """Strip a required string and reject blank values."""
    if not isinstance(value, str):
        raise ValueError("must be a string")
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("must not be blank")
    return cleaned


def optional_text(value: str | None) -> str | None:
    """Strip an optional string and store blanks as null."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("must be a string")
    cleaned = value.strip()
    return cleaned or None
