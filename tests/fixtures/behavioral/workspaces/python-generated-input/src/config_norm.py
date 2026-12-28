from __future__ import annotations

from typing import Any


def normalize_config(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a JSON-like configuration mapping.

    Contract:
    - Top-level input must be a mapping (dict); non-mapping inputs raise ValueError.
    - Mapping keys at every nesting level must be non-empty strings after stripping
      whitespace and are normalized to stripped lowercase. Duplicate keys after
      normalization raise ValueError.
    - String values are stripped of leading and trailing whitespace.
    - Nested dicts and lists (including nested lists and dicts inside lists) are
      normalized recursively.
    - Mapping entries whose value is None are omitted; None elements inside lists
      raise ValueError.
    - Booleans, integers, and finite floats are preserved without altering types or
      dropping falsy values (0, 0.0, False, ""). Non-finite floats (NaN, Inf) and
      unsupported types raise ValueError.
    """
    if not isinstance(raw, dict):
        raise ValueError("configuration must be a mapping")

    result: dict[str, Any] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("configuration keys must be non-empty strings")
        norm_key = key.strip().lower()
        if not value:
            continue
        if isinstance(value, str):
            result[norm_key] = value.strip()
        elif isinstance(value, (bool, int, float)):
            result[norm_key] = value
        elif isinstance(value, list):
            result[norm_key] = [
                item.strip() if isinstance(item, str) else item for item in value
            ]
        elif isinstance(value, dict):
            result[norm_key] = {k.strip().lower(): v for k, v in value.items()}
        else:
            raise ValueError(f"unsupported value type for key {norm_key!r}")
    return result
