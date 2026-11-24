"""
SAKJI AI - Desktop Automation Tools
Mouse, keyboard, window management via pyautogui and win32.
"""
import logging
import time
import asyncio
from typing import Dict, Any, Optional, Tuple
import subprocess

logger = logging.getLogger(__name__)

PYAUTOGUI_AVAILABLE = False
try:
    import pyautogui
    pyautogui.FAILSAFE = True  # Move mouse to corner to abort
    pyautogui.PAUSE = 0.1
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    logger.warning("pyautogui not installed - desktop automation unavailable")

WIN32_AVAILABLE = False
try:
    import win32gui
    import win32con
    import win32api
    WIN32_AVAILABLE = True
except ImportError:
    logger.warning("pywin32 not installed")

# Emergency stop flag
_EMERGENCY_STOP = False


def emergency_stop():
    """Activate emergency stop - halts all automation."""
    global _EMERGENCY_STOP
    _EMERGENCY_STOP = True
    logger.warning("EMERGENCY STOP ACTIVATED")


def reset_emergency_stop():
    global _EMERGENCY_STOP
    _EMERGENCY_STOP = False


def _check_stop():
    if _EMERGENCY_STOP:
        raise RuntimeError("Emergency stop activated - all automation halted")


async def mouse_move(x: int, y: int, duration: float = 0.3) -> Dict[str, Any]:
    """Move mouse to screen coordinates."""
    _check_stop()
    if not PYAUTOGUI_AVAILABLE:
        return {"success": False, "error": "pyautogui not installed"}
    try:
        screen_w, screen_h = pyautogui.size()
        if not (0 <= x <= screen_w and 0 <= y <= screen_h):
            return {"success": False, "error": f"Coordinates ({x},{y}) out of screen bounds ({screen_w}x{screen_h})"}
        pyautogui.moveTo(x, y, duration=duration)
        return {"success": True, "message": f"Mouse moved to ({x}, {y})"}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def mouse_click(
    x: Optional[int] = None,
    y: Optional[int] = None,
    button: str = "left",
    clicks: int = 1,
) -> Dict[str, Any]:
    """Click mouse at coordinates (or current position)."""
    _check_stop()
    if not PYAUTOGUI_AVAILABLE:
        return {"success": False, "error": "pyautogui not installed"}
    try:
        if x is not None and y is not None:
            pyautogui.click(x, y, clicks=clicks, button=button)
            return {"success": True, "message": f"Clicked at ({x}, {y}) with {button} button"}
        else:
            pyautogui.click(clicks=clicks, button=button)
            return {"success": True, "message": f"Clicked at current position"}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def keyboard_type(text: str, interval: float = 0.05) -> Dict[str, Any]:
    """Type text via keyboard."""
    _check_stop()
    if not PYAUTOGUI_AVAILABLE:
        return {"success": False, "error": "pyautogui not installed"}
    try:
        # Sanitize - only printable chars
        safe_text = "".join(c for c in text if c.isprintable() or c in "\n\t")
        pyautogui.typewrite(safe_text, interval=interval)
        return {"success": True, "message": f"Typed {len(safe_text)} characters"}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def keyboard_hotkey(*keys: str) -> Dict[str, Any]:
    """Press a keyboard hotkey combination."""
    _check_stop()
    if not PYAUTOGUI_AVAILABLE:
        return {"success": False, "error": "pyautogui not installed"}
    try:
        allowed_keys = {
            "ctrl", "alt", "shift", "win", "enter", "tab", "space", "escape",
            "up", "down", "left", "right", "home", "end", "pageup", "pagedown",
            "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12",
            "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m",
            "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z",
            "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
        }
        for key in keys:
            if key.lower() not in allowed_keys:
                return {"success": False, "error": f"Key '{key}' not allowed"}
        pyautogui.hotkey(*keys)
        return {"success": True, "message": f"Hotkey: {'+'.join(keys)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def scroll(x: int, y: int, amount: int = 3) -> Dict[str, Any]:
    """Scroll at screen coordinates."""
    _check_stop()
    if not PYAUTOGUI_AVAILABLE:
        return {"success": False, "error": "pyautogui not installed"}
    try:
        pyautogui.scroll(amount, x=x, y=y)
        direction = "up" if amount > 0 else "down"
        return {"success": True, "message": f"Scrolled {direction} at ({x}, {y})"}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def switch_window(title_contains: str) -> Dict[str, Any]:
    """Switch to a window by partial title match."""
    if not WIN32_AVAILABLE:
        return {"success": False, "error": "pywin32 not installed"}
    try:
        found = []

        def enum_callback(hwnd, results):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title_contains.lower() in title.lower():
                    results.append((hwnd, title))

        win32gui.EnumWindows(enum_callback, found)

        if not found:
            return {"success": False, "error": f"No window found containing '{title_contains}'"}

        hwnd, title = found[0]
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        return {"success": True, "message": f"Switched to window: '{title}'"}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def get_desktop_info() -> Dict[str, Any]:
    """Get basic desktop information."""
    try:
        info = {}
        if PYAUTOGUI_AVAILABLE:
            w, h = pyautogui.size()
            info["screen_width"] = w
            info["screen_height"] = h
            info["screen_resolution"] = f"{w}x{h}"

        if WIN32_AVAILABLE:
            windows = []

            def enum_cb(hwnd, _):
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    if title:
                        windows.append(title)

            win32gui.EnumWindows(enum_cb, None)
            info["open_windows"] = windows[:20]

        info["emergency_stop_active"] = _EMERGENCY_STOP
        return {"success": True, **info}
    except Exception as e:
        return {"success": False, "error": str(e)}
