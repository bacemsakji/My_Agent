"""
MyAgent - Terminal Tools
Secure command execution with allowlist and audit logging.
"""
import asyncio
import logging
import os
import re
from pathlib import Path
from typing import Dict, Any, Optional

from security.permissions import resolve_safe_path, PathSecurityError, validate_command
from security.permissions import PermissionError as AppPermError
from config.settings import settings

logger = logging.getLogger(__name__)

# Allowed command prefixes (expanded allowlist)
ALLOWED_PREFIXES = [
    "git", "git.exe",
    "python", "python3", "py",
    "pip", "pip3",
    "npm", "node", "npx", "pnpm",
    "echo",
    "dir", "ls", "pwd", "cd",
    "type", "cat",
    "copy", "xcopy",
    "mkdir", "md",
    "Get-", "Set-Location", "Write-", "Read-",
    "Invoke-Item",
    "Start-Process",
    "Test-Path",
    "Get-Content",
    "Get-ChildItem",
    "New-Item",
    "Remove-Item -Path",
    "where", "which",
    "curl",
    "mvn", "gradle", "dotnet",
    "docker", "kubectl",
    "agy", "antigravity",
]


def _is_single_allowed(subcmd: str) -> bool:
    sub = subcmd.strip().lower()
    if not sub:
        return True
    for prefix in ALLOWED_PREFIXES:
        p = prefix.strip().lower()
        if sub == p or sub.startswith(p + " ") or sub.startswith(p + "."):
            return True
    return False


def _is_allowed_command(command: str) -> bool:
    """Check if command (or all chained commands) are in the allowlist."""
    # Split by &&, ||, or ;
    subcmds = re.split(r'\s*(?:&&|;|\|\|)\s*', command)
    return all(_is_single_allowed(sub) for sub in subcmds if sub.strip())


async def execute_command(
    command: str,
    working_directory: Optional[str] = None,
    timeout: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Execute a PowerShell command safely.
    - Validates against allowlist and blocklist
    - Captures stdout, stderr, exit code
    - Enforces timeout
    """
    try:
        # Blocklist check
        try:
            validate_command(command)
        except AppPermError as e:
            return {"success": False, "error": str(e), "blocked": True}

        # Allowlist check
        if not _is_allowed_command(command):
            return {
                "success": False,
                "error": (
                    f"Command not in allowlist. Only specific commands are permitted. "
                    f"Allowed prefixes include: git, python, pip, npm, dir, echo, Get-, etc."
                ),
                "blocked": True,
            }

        # Resolve working directory
        cwd = str(Path.home())
        if working_directory:
            try:
                safe_cwd = resolve_safe_path(working_directory)
                if safe_cwd.exists() and safe_cwd.is_dir():
                    cwd = str(safe_cwd)
                elif safe_cwd.exists() and safe_cwd.is_file():
                    cwd = str(safe_cwd.parent)
                else:
                    return {"success": False, "error": f"Working directory does not exist: {working_directory}"}
            except PathSecurityError as e:
                return {"success": False, "error": str(e)}

        actual_timeout = timeout or settings.command_timeout_seconds

        # Normalize bash/cmd style '&&' to PowerShell separator ';' for Windows PowerShell compatibility
        ps_command = command.replace("&&", ";")

        # Execute via PowerShell
        proc = await asyncio.create_subprocess_exec(
            "powershell", "-NoProfile", "-NonInteractive", "-Command", ps_command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=actual_timeout
            )
        except asyncio.TimeoutError:
            proc.kill()
            return {
                "success": False,
                "error": f"Command timed out after {actual_timeout}s",
                "timed_out": True,
            }

        stdout_text = stdout.decode("utf-8", errors="replace").strip()
        stderr_text = stderr.decode("utf-8", errors="replace").strip()
        exit_code = proc.returncode

        logger.info(f"Command executed: {command[:100]} -> exit={exit_code}")

        return {
            "success": exit_code == 0,
            "command": command,
            "stdout": stdout_text[:10000] if stdout_text else "",
            "stderr": stderr_text[:5000] if stderr_text else "",
            "exit_code": exit_code,
            "working_directory": cwd or os.getcwd(),
        }

    except Exception as e:
        logger.exception("execute_command failed")
        return {"success": False, "error": str(e)}


async def run_python_script(script_path: str, args: str = "") -> Dict[str, Any]:
    """Run a Python script from an allowed path."""
    try:
        safe_path = resolve_safe_path(script_path)
        if not safe_path.exists():
            return {"success": False, "error": f"Script not found: {script_path}"}
        if safe_path.suffix != ".py":
            return {"success": False, "error": "Only .py files can be executed"}

        command = f"python \"{safe_path}\" {args}"
        return await execute_command(command, working_directory=str(safe_path.parent))

    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def open_terminal(directory: Optional[str] = None, command: Optional[str] = None) -> Dict[str, Any]:
    """Open a visible terminal window in a directory and optionally run a command."""
    try:
        cwd = str(resolve_safe_path(directory)) if directory else str(Path.home())
        if not Path(cwd).is_dir():
            return {"success": False, "error": f"Directory not found: {cwd}"}

        if command:
            is_safe, reason = is_command_safe(command)
            if not is_safe:
                return {"success": False, "error": f"Command blocked: {reason}"}
            # Normalize && to ; for Windows PowerShell
            ps_cmd = command.replace(" && ", " ; ")
            subprocess.Popen(
                ["powershell.exe", "-NoExit", "-Command", ps_cmd],
                cwd=cwd,
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )
            return {
                "success": True,
                "message": f"Opened terminal in '{cwd}' and running: {command}",
                "directory": cwd,
                "command": command,
            }
        else:
            subprocess.Popen(
                ["powershell.exe", "-NoExit"],
                cwd=cwd,
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )
            return {
                "success": True,
                "message": f"Opened terminal in '{cwd}'",
                "directory": cwd,
            }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("open_terminal failed")
        return {"success": False, "error": str(e)}
