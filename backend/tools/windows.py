"""
MyAgent - Windows Control Tools
Application management, process info, screenshots, system info.
"""
import os
import base64
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, List, Optional
import psutil

from security.permissions import validate_app_name, PermissionError as AppPermError
from config.settings import settings

logger = logging.getLogger(__name__)

try:
    import win32gui
    import win32process
    import win32con
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False
    logger.warning("pywin32 not available - some Windows features limited")

try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = False  # We use alternative for screenshots
except ImportError:
    PYAUTOGUI_AVAILABLE = False


# App name to executable mapping
APP_MAP = {
    "notepad": "notepad.exe",
    "notepad++": "notepad++.exe",
    "code": "code",
    "vscode": "code",
    "vs code": "code",
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "firefox": "firefox.exe",
    "edge": "msedge.exe",
    "microsoft edge": "msedge.exe",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "powershell": "powershell.exe",
    "windows terminal": "wt.exe",
    "terminal": "wt.exe",
    "calc": "calc.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "discord": "discord.exe",
    "slack": "slack.exe",
    "teams": "teams.exe",
    "spotify": "spotify.exe",
    "vlc": "vlc.exe",
    "task manager": "taskmgr.exe",
    "wordpad": "wordpad.exe",
}


async def open_application(name: str, path: Optional[str] = None) -> Dict[str, Any]:
    """Open an application by name or path."""
    try:
        name_lower = name.lower().strip()

        # If explicit path given
        if path:
            from security.permissions import resolve_safe_path
            safe_path = resolve_safe_path(path)
            if not safe_path.exists():
                return {"success": False, "error": f"Executable not found: {path}"}
            subprocess.Popen([str(safe_path)], shell=False)
            return {"success": True, "message": f"Opened: {safe_path.name}"}

        # Look up in app map
        executable = None
        for key, exe in APP_MAP.items():
            if key in name_lower or name_lower in key:
                executable = exe
                break

        if not executable:
            # Try direct name
            executable = name_lower
            if not executable.endswith(".exe") and not executable.endswith(".exe"):
                executable = executable + ".exe"

        # Validate against allowlist
        try:
            validate_app_name(name)
        except AppPermError as e:
            return {"success": False, "error": str(e)}

        # Try to start
        try:
            if executable == "code":
                subprocess.Popen(["cmd", "/c", "code"], shell=False)
            else:
                os.startfile(executable) if os.path.exists(executable) else subprocess.Popen(
                    executable, shell=True
                )
            return {"success": True, "message": f"Opening: {name}"}
        except FileNotFoundError:
            # Try with 'start' command
            subprocess.Popen(["cmd", "/c", "start", executable], shell=False)
            return {"success": True, "message": f"Opening: {name} (via shell)"}

    except Exception as e:
        logger.exception("open_application failed")
        return {"success": False, "error": str(e)}


async def close_application(name: str) -> Dict[str, Any]:
    """Close an application by name (gracefully)."""
    try:
        name_lower = name.lower().strip()
        killed = []

        for proc in psutil.process_iter(["pid", "name", "status"]):
            try:
                proc_name = proc.info["name"].lower()
                if name_lower in proc_name or proc_name.startswith(name_lower):
                    proc.terminate()
                    killed.append({"pid": proc.info["pid"], "name": proc.info["name"]})
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if killed:
            return {
                "success": True,
                "message": f"Terminated {len(killed)} process(es) for '{name}'",
                "killed": killed,
            }
        else:
            return {"success": False, "error": f"No running process found matching '{name}'"}

    except Exception as e:
        logger.exception("close_application failed")
        return {"success": False, "error": str(e)}


async def list_processes() -> Dict[str, Any]:
    """List all running processes."""
    try:
        procs = []
        for proc in psutil.process_iter(["pid", "name", "status", "cpu_percent", "memory_percent"]):
            try:
                info = proc.info
                procs.append({
                    "pid": info["pid"],
                    "name": info["name"],
                    "status": info["status"],
                    "cpu_percent": round(info.get("cpu_percent") or 0, 1),
                    "memory_percent": round(info.get("memory_percent") or 0, 1),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        # Sort by memory usage
        procs.sort(key=lambda x: x["memory_percent"], reverse=True)

        return {
            "success": True,
            "process_count": len(procs),
            "processes": procs[:100],  # Return top 100
        }
    except Exception as e:
        logger.exception("list_processes failed")
        return {"success": False, "error": str(e)}


async def get_active_window() -> Dict[str, Any]:
    """Get the currently active window."""
    try:
        if WIN32_AVAILABLE:
            hwnd = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(hwnd)
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            try:
                proc = psutil.Process(pid)
                proc_name = proc.name()
            except Exception:
                proc_name = "unknown"
            return {
                "success": True,
                "title": title,
                "pid": pid,
                "process_name": proc_name,
            }
        else:
            return {"success": False, "error": "win32gui not available"}
    except Exception as e:
        logger.exception("get_active_window failed")
        return {"success": False, "error": str(e)}


async def take_screenshot() -> Dict[str, Any]:
    """Take a screenshot and return as base64 PNG."""
    try:
        # Try using PIL/Pillow
        try:
            from PIL import ImageGrab
            img = ImageGrab.grab()
            # Save to temp
            tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
            img.save(tmp.name, "PNG")
            tmp.close()

            with open(tmp.name, "rb") as f:
                data = base64.b64encode(f.read()).decode("utf-8")
            os.unlink(tmp.name)

            return {
                "success": True,
                "format": "png",
                "width": img.width,
                "height": img.height,
                "image_base64": data,
                "message": f"Screenshot captured ({img.width}x{img.height})",
            }
        except ImportError:
            pass

        # Fallback: PowerShell screenshot
        ps_script = """
Add-Type -AssemblyName System.Windows.Forms
$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bitmap = New-Object System.Drawing.Bitmap($screen.Width, $screen.Height)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.CopyFromScreen($screen.Location, [System.Drawing.Point]::Empty, $screen.Size)
$tmpFile = [System.IO.Path]::GetTempFileName() + '.png'
$bitmap.Save($tmpFile)
Write-Output $tmpFile
"""
        result = subprocess.run(
            ["powershell", "-Command", ps_script],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode == 0:
            tmp_path = result.stdout.strip()
            if os.path.exists(tmp_path):
                with open(tmp_path, "rb") as f:
                    data = base64.b64encode(f.read()).decode("utf-8")
                os.unlink(tmp_path)
                return {
                    "success": True,
                    "format": "png",
                    "image_base64": data,
                    "message": "Screenshot captured via PowerShell",
                }

        return {"success": False, "error": "Screenshot failed - Pillow not installed"}

    except Exception as e:
        logger.exception("take_screenshot failed")
        return {"success": False, "error": str(e)}


async def get_system_info() -> Dict[str, Any]:
    """Get CPU, RAM, disk and network statistics."""
    try:
        cpu_percent = psutil.cpu_percent(interval=0.5)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        disks = []
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disks.append({
                    "device": partition.device,
                    "mountpoint": partition.mountpoint,
                    "fstype": partition.fstype,
                    "total": _fmt_bytes(usage.total),
                    "used": _fmt_bytes(usage.used),
                    "free": _fmt_bytes(usage.free),
                    "percent": usage.percent,
                })
            except Exception:
                continue

        return {
            "success": True,
            "cpu": {
                "percent": cpu_percent,
                "cores": psutil.cpu_count(),
                "logical_cores": psutil.cpu_count(logical=True),
            },
            "memory": {
                "total": _fmt_bytes(memory.total),
                "available": _fmt_bytes(memory.available),
                "used": _fmt_bytes(memory.used),
                "percent": memory.percent,
            },
            "disks": disks,
            "boot_time": psutil.boot_time(),
        }
    except Exception as e:
        logger.exception("get_system_info failed")
        return {"success": False, "error": str(e)}


def _fmt_bytes(size: int) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def _find_windows_by_title(title: str) -> List[tuple]:
    """Return list of (hwnd, window_title) matching title or process name (case-insensitive)."""
    if not WIN32_AVAILABLE:
        return []
    matches = []
    target = title.lower().strip()

    def _enum_cb(hwnd, _):
        if win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
            w_title = win32gui.GetWindowText(hwnd)
            if not w_title:
                return
            if target in w_title.lower():
                matches.append((hwnd, w_title))
                return
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                proc_name = psutil.Process(pid).name().lower()
                if target in proc_name or proc_name.replace(".exe", "") in target:
                    matches.append((hwnd, w_title))
            except Exception:
                pass

    win32gui.EnumWindows(_enum_cb, None)
    return matches


async def minimize_window(title: str) -> Dict[str, Any]:
    """Minimize an open window whose title contains the given text."""
    if not WIN32_AVAILABLE:
        return {"success": False, "error": "pywin32 not available"}
    try:
        matches = _find_windows_by_title(title)
        if not matches:
            return {"success": False, "error": f"No visible window found matching '{title}'"}
        minimized = []
        for hwnd, w_title in matches:
            win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
            minimized.append(w_title)
        return {"success": True, "message": f"Minimized: {', '.join(minimized)}", "windows": minimized}
    except Exception as e:
        logger.exception("minimize_window failed")
        return {"success": False, "error": str(e)}


async def minimize_all_windows() -> Dict[str, Any]:
    """Minimize all open windows and show the desktop."""
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).MinimizeAll()"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return {"success": True, "message": "Minimized all windows and showed desktop"}
    except Exception as e:
        logger.exception("minimize_all_windows failed")
        return {"success": False, "error": str(e)}


async def restore_window(title: str) -> Dict[str, Any]:
    """Restore/open a minimized window and bring it to the foreground."""
    if not WIN32_AVAILABLE:
        return {"success": False, "error": "pywin32 not available"}
    try:
        matches = _find_windows_by_title(title)
        if not matches:
            return {"success": False, "error": f"No window found matching '{title}'"}
        restored = []
        for hwnd, w_title in matches:
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            try:
                win32gui.SetForegroundWindow(hwnd)
            except Exception:
                pass
            restored.append(w_title)
        return {"success": True, "message": f"Restored: {', '.join(restored)}", "windows": restored}
    except Exception as e:
        logger.exception("restore_window failed")
        return {"success": False, "error": str(e)}
