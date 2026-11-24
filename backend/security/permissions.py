"""
SAKJI AI - Permission & Path Security
"""
import os
from pathlib import Path
from typing import List
from config.settings import settings


class PathSecurityError(Exception):
    pass


class PermissionError(Exception):
    pass


USER_DIR_SHORTCUTS = {
    "downloads": Path.home() / "Downloads",
    "desktop": Path.home() / "Desktop",
    "documents": Path.home() / "Documents",
    "pictures": Path.home() / "Pictures",
    "music": Path.home() / "Music",
    "videos": Path.home() / "Videos",
    "projects": Path.home() / "Projects",
    "home": Path.home(),
    "~": Path.home(),
}


def resolve_safe_path(path: str) -> Path:
    """
    Resolve path and validate it's within an allowed directory.
    Supports user folder aliases (e.g. 'Downloads', 'Desktop', '~/...').
    """
    clean = path.strip().replace('"', '').replace("'", "")
    clean_lower = clean.lower().replace('/', '\\')

    # Direct shortcut match (e.g. "Downloads", "Desktop")
    if clean_lower in USER_DIR_SHORTCUTS:
        return USER_DIR_SHORTCUTS[clean_lower].resolve()

    # Relative path starting with a shortcut (e.g. "Desktop\test_folder", "Downloads/file.pdf")
    for shortcut, base_path in USER_DIR_SHORTCUTS.items():
        if clean_lower.startswith(f"{shortcut}\\") or clean_lower.startswith(f"{shortcut}/"):
            rel_part = clean[len(shortcut) + 1:]
            return (base_path / rel_part).resolve()

    # Expand ~
    if clean.startswith("~"):
        expanded = Path(clean).expanduser()
        return expanded.resolve()

    # If path is relative and exists in user home
    p = Path(clean)
    if not p.is_absolute():
        home_candidate = Path.home() / p
        if home_candidate.exists():
            return home_candidate.resolve()

    try:
        resolved = p.resolve()
    except Exception as e:
        raise PathSecurityError(f"Invalid path: {e}")

    # Check against allowed directories
    allowed = [Path(d).resolve() for d in settings.allowed_directories]

    for allowed_dir in allowed:
        try:
            resolved.relative_to(allowed_dir)
            return resolved
        except ValueError:
            continue

    # If allowed contains root drive (e.g. C:\)
    for allowed_dir in allowed:
        if str(resolved).lower().startswith(str(allowed_dir).lower()):
            return resolved

    raise PathSecurityError(
        f"Access denied: '{path}' is outside allowed directories. "
        f"Allowed: {[str(d) for d in allowed]}"
    )


def is_path_allowed(path: str) -> bool:
    try:
        resolve_safe_path(path)
        return True
    except PathSecurityError:
        return False


def validate_app_name(name: str) -> str:
    """Ensure the application name is in the allowlist."""
    name_lower = name.lower().strip()
    for allowed in settings.allowed_applications:
        if allowed.lower() in name_lower or name_lower in allowed.lower():
            return name_lower
    raise PermissionError(
        f"Application '{name}' is not in the allowed list. "
        f"Allowed: {settings.allowed_applications}"
    )


def validate_command(command: str) -> str:
    """Check command against blocklist."""
    command_lower = command.lower()
    for blocked in settings.blocked_commands:
        if blocked.lower() in command_lower:
            raise PermissionError(
                f"Command blocked: contains forbidden pattern '{blocked}'"
            )
    return command


def requires_confirmation(tool_name: str) -> bool:
    return tool_name in settings.require_confirmation_for
