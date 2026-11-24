"""
SAKJI AI - Input Validator
Validates and sanitizes AI-generated tool arguments before execution.
"""
import re
from typing import Any, Dict
from pydantic import BaseModel, validator


DANGEROUS_PATTERNS = [
    r"\.\.[\\/]",          # Path traversal
    r"[;&|`$]",            # Shell injection
    r"<script",            # XSS
    r"__import__",         # Python injection
    r"eval\s*\(",          # eval
    r"exec\s*\(",          # exec
]


def sanitize_string(value: str, field_name: str = "value") -> str:
    """Remove or reject strings with dangerous patterns."""
    if not isinstance(value, str):
        return value

    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, value, re.IGNORECASE):
            raise ValueError(f"Unsafe {field_name}: blocked pattern detected")

    return value.strip()


def validate_tool_args(tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate tool arguments. Returns cleaned args or raises ValueError.
    Path-like args are checked via permissions module separately.
    """
    cleaned = {}
    for key, val in args.items():
        if isinstance(val, str):
            # Allow paths (they'll be checked by resolve_safe_path)
            if "path" in key.lower() or "dir" in key.lower() or "file" in key.lower():
                cleaned[key] = val.strip()
            # Code content and terminal commands have their own domain-specific validators
            elif tool_name in ("execute_command", "create_file", "edit_file"):
                cleaned[key] = val.strip() if key == "command" else val
            else:
                cleaned[key] = sanitize_string(val, key)
        elif isinstance(val, (int, float, bool)):
            cleaned[key] = val
        elif isinstance(val, list):
            cleaned[key] = [
                sanitize_string(str(v), f"{key}[{i}]")
                if isinstance(v, str) else v
                for i, v in enumerate(val)
            ]
        elif isinstance(val, dict):
            cleaned[key] = val  # Nested dicts passed through (content edits)
        elif val is None:
            cleaned[key] = val
        else:
            cleaned[key] = val

    return cleaned
