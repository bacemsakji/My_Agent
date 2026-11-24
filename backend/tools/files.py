"""
SAKJI AI - File Management Tools
Complete implementation with safety, backups, and diff support.
"""
import os
import shutil
import difflib
import fnmatch
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import send2trash

from security.permissions import resolve_safe_path, PathSecurityError
from config.settings import settings

logger = logging.getLogger(__name__)

BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

MAX_READ_BYTES = settings.max_file_size_mb * 1024 * 1024


def _fmt_size(size: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


async def list_directory(path: str = ".") -> Dict[str, Any]:
    """List contents of a directory."""
    try:
        safe_path = resolve_safe_path(path)
        if not safe_path.exists():
            return {"success": False, "error": f"Path does not exist: {path}"}
        if not safe_path.is_dir():
            return {"success": False, "error": f"Not a directory: {path}"}

        items = []
        for entry in sorted(safe_path.iterdir()):
            try:
                stat = entry.stat()
                items.append({
                    "name": entry.name,
                    "type": "directory" if entry.is_dir() else "file",
                    "size": _fmt_size(stat.st_size) if entry.is_file() else None,
                    "size_bytes": stat.st_size if entry.is_file() else None,
                    "modified": stat.st_mtime,
                    "extension": entry.suffix.lower() if entry.is_file() else None,
                })
            except PermissionError:
                items.append({"name": entry.name, "type": "unknown", "error": "Permission denied"})

        return {
            "success": True,
            "path": str(safe_path),
            "item_count": len(items),
            "items": items,
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("list_directory failed")
        return {"success": False, "error": str(e)}


async def search_files(query: str, directory: str = ".") -> Dict[str, Any]:
    """Search for files matching a name pattern recursively."""
    try:
        safe_dir = resolve_safe_path(directory)
        if not safe_dir.exists():
            return {"success": False, "error": f"Directory not found: {directory}"}

        results = []
        query_lower = query.lower()
        for root, dirs, files in os.walk(safe_dir):
            # Skip hidden dirs
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for fname in files:
                if query_lower in fname.lower() or fnmatch.fnmatch(fname.lower(), f"*{query_lower}*"):
                    full_path = Path(root) / fname
                    try:
                        stat = full_path.stat()
                        results.append({
                            "name": fname,
                            "path": str(full_path),
                            "size": _fmt_size(stat.st_size),
                            "modified": stat.st_mtime,
                        })
                    except Exception:
                        results.append({"name": fname, "path": str(full_path)})

            if len(results) >= 100:
                break

        return {
            "success": True,
            "query": query,
            "directory": str(safe_dir),
            "count": len(results),
            "results": results,
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("search_files failed")
        return {"success": False, "error": str(e)}


async def read_file(path: str) -> Dict[str, Any]:
    """Read a file and return its content."""
    try:
        safe_path = resolve_safe_path(path)
        if not safe_path.exists():
            return {"success": False, "error": f"File not found: {path}"}
        if not safe_path.is_file():
            return {"success": False, "error": f"Not a file: {path}"}

        size = safe_path.stat().st_size
        if size > MAX_READ_BYTES:
            return {
                "success": False,
                "error": f"File too large ({_fmt_size(size)}). Max: {settings.max_file_size_mb}MB",
            }

        # Try to read as text; fall back to binary info
        try:
            content = safe_path.read_text(encoding="utf-8", errors="replace")
            truncated = False
            if len(content) > 50000:
                content = content[:50000]
                truncated = True
            return {
                "success": True,
                "path": str(safe_path),
                "content": content,
                "size": _fmt_size(size),
                "encoding": "utf-8",
                "truncated": truncated,
                "line_count": content.count("\n") + 1,
            }
        except Exception:
            return {
                "success": True,
                "path": str(safe_path),
                "content": f"[Binary file - {_fmt_size(size)}]",
                "size": _fmt_size(size),
                "encoding": "binary",
            }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("read_file failed")
        return {"success": False, "error": str(e)}


async def create_file(path: str, content: str = "") -> Dict[str, Any]:
    """Create a new file with given content."""
    try:
        safe_path = resolve_safe_path(path)
        if safe_path.exists():
            return {"success": False, "error": f"File already exists: {path}. Use edit_file to modify it."}

        safe_path.parent.mkdir(parents=True, exist_ok=True)
        safe_path.write_text(content, encoding="utf-8")

        return {
            "success": True,
            "path": str(safe_path),
            "message": f"File created successfully: {safe_path.name}",
            "size": _fmt_size(len(content.encode("utf-8"))),
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("create_file failed")
        return {"success": False, "error": str(e)}


async def edit_file(path: str, new_content: str, instruction: str = "") -> Dict[str, Any]:
    """
    Edit a file: creates a backup, writes new content, returns a diff.
    The caller must have already confirmed this action.
    """
    try:
        safe_path = resolve_safe_path(path)
        if not safe_path.exists():
            return {"success": False, "error": f"File not found: {path}"}
        if not safe_path.is_file():
            return {"success": False, "error": f"Not a file: {path}"}

        # Read original
        original = safe_path.read_text(encoding="utf-8", errors="replace")

        # Create backup
        backup_path = BACKUP_DIR / f"{safe_path.name}.{int(Path(path).stat().st_mtime)}.bak"
        shutil.copy2(str(safe_path), str(backup_path))

        # Write new content
        safe_path.write_text(new_content, encoding="utf-8")

        # Generate diff
        diff_lines = list(difflib.unified_diff(
            original.splitlines(keepends=True),
            new_content.splitlines(keepends=True),
            fromfile=f"original/{safe_path.name}",
            tofile=f"modified/{safe_path.name}",
            n=3,
        ))
        diff = "".join(diff_lines[:200]) if diff_lines else "(no changes)"

        return {
            "success": True,
            "path": str(safe_path),
            "backup_path": str(backup_path),
            "message": f"File edited successfully",
            "instruction": instruction,
            "diff": diff,
            "lines_changed": len([l for l in diff_lines if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]),
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("edit_file failed")
        return {"success": False, "error": str(e)}


async def delete_file(path: str, permanent: bool = False) -> Dict[str, Any]:
    """
    Delete a file. By default moves to Recycle Bin.
    permanent=True only if the user explicitly confirmed.
    """
    try:
        safe_path = resolve_safe_path(path)
        if not safe_path.exists():
            return {"success": False, "error": f"File not found: {path}"}

        if permanent:
            safe_path.unlink()
            return {
                "success": True,
                "path": str(safe_path),
                "message": f"File permanently deleted: {safe_path.name}",
            }
        else:
            send2trash.send2trash(str(safe_path))
            return {
                "success": True,
                "path": str(safe_path),
                "message": f"File moved to Recycle Bin: {safe_path.name}",
            }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("delete_file failed")
        return {"success": False, "error": str(e)}


async def rename_file(old_path: str, new_name: str) -> Dict[str, Any]:
    """Rename a file within the same directory."""
    try:
        safe_old = resolve_safe_path(old_path)
        if not safe_old.exists():
            return {"success": False, "error": f"File not found: {old_path}"}

        # Validate new_name has no path separators
        if any(c in new_name for c in ["/", "\\", ":"]):
            return {"success": False, "error": "new_name must be a filename only, not a path"}

        new_path = safe_old.parent / new_name
        safe_old.rename(new_path)

        return {
            "success": True,
            "old_path": str(safe_old),
            "new_path": str(new_path),
            "message": f"Renamed '{safe_old.name}' to '{new_name}'",
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("rename_file failed")
        return {"success": False, "error": str(e)}


async def copy_file(source: str, destination: str) -> Dict[str, Any]:
    """Copy a file to destination."""
    try:
        safe_src = resolve_safe_path(source)
        safe_dst = resolve_safe_path(destination)

        if not safe_src.exists():
            return {"success": False, "error": f"Source not found: {source}"}

        safe_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(safe_src), str(safe_dst))

        return {
            "success": True,
            "source": str(safe_src),
            "destination": str(safe_dst),
            "message": f"Copied '{safe_src.name}' to '{safe_dst}'",
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("copy_file failed")
        return {"success": False, "error": str(e)}


async def move_file(source: str, destination: str) -> Dict[str, Any]:
    """Move a file to destination."""
    try:
        safe_src = resolve_safe_path(source)
        safe_dst = resolve_safe_path(destination)

        if not safe_src.exists():
            return {"success": False, "error": f"Source not found: {source}"}

        safe_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(safe_src), str(safe_dst))

        return {
            "success": True,
            "source": str(safe_src),
            "destination": str(safe_dst),
            "message": f"Moved '{safe_src.name}' to '{safe_dst}'",
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("move_file failed")
        return {"success": False, "error": str(e)}


async def create_directory(path: str) -> Dict[str, Any]:
    """Create a new folder/directory."""
    try:
        safe_path = resolve_safe_path(path)
        if safe_path.exists():
            return {"success": False, "error": f"Folder already exists: {path}"}

        safe_path.mkdir(parents=True, exist_ok=True)
        return {
            "success": True,
            "path": str(safe_path),
            "message": f"Folder created successfully: {safe_path.name}",
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("create_directory failed")
        return {"success": False, "error": str(e)}
