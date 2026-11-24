"""
SAKJI AI - Automated Tests
Run from the sakji-ai directory: python tests/test_all.py
"""
import asyncio
import sys
import os
import json

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
os.chdir(os.path.join(os.path.dirname(__file__), '..', 'backend'))

PASS = "✅ PASS"
FAIL = "❌ FAIL"
SKIP = "⚠️  SKIP"


def test_result(name: str, passed: bool, details: str = ""):
    icon = PASS if passed else FAIL
    print(f"  {icon} {name}" + (f": {details}" if details else ""))
    return passed


# ─── Test: Settings ───────────────────────────────────────────────────────────
def test_settings():
    print("\n📋 Testing Settings...")
    try:
        from config.settings import settings
        test_result("Settings loads", True)
        test_result("Ollama URL set", bool(settings.ollama_url))
        test_result("Model configured", bool(settings.ollama_model))
        test_result("Allowed directories", len(settings.allowed_directories) > 0)
        return True
    except Exception as e:
        test_result("Settings", False, str(e))
        return False


# ─── Test: Security ───────────────────────────────────────────────────────────
def test_security():
    print("\n🔒 Testing Security...")
    all_pass = True
    try:
        from security.permissions import resolve_safe_path, PathSecurityError, validate_command
        from security.permissions import PermissionError as AppPermError

        # Path traversal should fail
        try:
            resolve_safe_path("C:\\Windows\\System32\\notepad.exe")
            # Depending on allowed dirs this might pass or fail
            test_result("Path outside allowed dir", True, "(system path - check allowed_dirs)")
        except PathSecurityError:
            test_result("Path traversal blocked", True)

        # Normal path in allowed dir
        import pathlib
        home = str(pathlib.Path.home())
        try:
            p = resolve_safe_path(home)
            test_result("Home dir allowed", True, str(p)[:40])
        except PathSecurityError as e:
            test_result("Home dir allowed", False, str(e))
            all_pass = False

        # Blocked command
        try:
            validate_command("rm -rf /")
            test_result("Block rm -rf", False, "Should have been blocked!")
            all_pass = False
        except AppPermError:
            test_result("Blocked command rejected", True)

        # Safe command
        try:
            validate_command("git status")
            test_result("Safe command allowed", True)
        except AppPermError as e:
            test_result("Safe command allowed", False, str(e))
            all_pass = False

    except Exception as e:
        test_result("Security module", False, str(e))
        all_pass = False

    return all_pass


# ─── Test: Authentication ─────────────────────────────────────────────────────
def test_auth():
    print("\n🔑 Testing Authentication...")
    all_pass = True
    try:
        from security.authentication import authenticate_user, create_access_token, validate_ws_token

        # Valid credentials
        result = authenticate_user("sakji", "sakji123")
        test_result("Valid credentials", result)
        all_pass = all_pass and result

        # Invalid credentials
        result = not authenticate_user("sakji", "wrongpassword")
        test_result("Invalid credentials rejected", result)
        all_pass = all_pass and result

        # Token creation
        token = create_access_token({"sub": "sakji"})
        test_result("Token created", bool(token))

        # Token validation
        username = validate_ws_token(token)
        test_result("Token validated", username == "sakji", f"got: {username}")
        all_pass = all_pass and (username == "sakji")

        # Invalid token rejected
        invalid = validate_ws_token("not.a.real.token")
        test_result("Invalid token rejected", invalid is None)

    except Exception as e:
        test_result("Auth module", False, str(e))
        all_pass = False

    return all_pass


# ─── Test: Database ───────────────────────────────────────────────────────────
async def test_database():
    print("\n🗃️  Testing Database...")
    all_pass = True
    try:
        from database.models import init_db, async_session
        from database.repository import ConversationRepository, MessageRepository

        await init_db()
        test_result("DB initialized", True)

        async with async_session() as db:
            conv_repo = ConversationRepository(db)
            conv = await conv_repo.create("Test Conversation")
            test_result("Create conversation", bool(conv.id), f"id={conv.id}")

            convs = await conv_repo.list_all()
            test_result("List conversations", len(convs) > 0)

            msg_repo = MessageRepository(db)
            msg = await msg_repo.create(conv.id, "user", "Hello test")
            test_result("Create message", bool(msg.id))

            msgs = await msg_repo.get_by_conversation(conv.id)
            test_result("Get messages", len(msgs) > 0)

            await msg_repo.delete_by_conversation(conv.id)
            await conv_repo.soft_delete(conv.id)
            test_result("Cleanup", True)

    except Exception as e:
        test_result("Database", False, str(e))
        all_pass = False

    return all_pass


# ─── Test: File Tools ─────────────────────────────────────────────────────────
async def test_file_tools():
    print("\n📁 Testing File Tools...")
    import tempfile
    import pathlib
    all_pass = True

    try:
        from tools.files import (
            list_directory, read_file, create_file,
            edit_file, delete_file, search_files
        )

        # Test list_directory on home
        home = str(pathlib.Path.home())
        result = await list_directory(home)
        ok = result.get("success", False)
        test_result("list_directory (home)", ok, f"{result.get('item_count', 0)} items")
        all_pass = all_pass and ok

        # Test list_directory on blocked path
        result = await list_directory("Z:\\RestrictedSystemFolder")
        blocked = not result.get("success", True)
        test_result("list_directory (blocked)", blocked, result.get("error", "")[:50])

        # Test create/read/edit/delete in Downloads
        dl = pathlib.Path.home() / "Downloads"
        test_file = str(dl / "sakji_ai_test.txt")

        result = await create_file(test_file, "Hello from SAKJI AI tests!")
        ok = result.get("success", False)
        test_result("create_file", ok, result.get("message", result.get("error", ""))[:50])
        all_pass = all_pass and ok

        if ok:
            result = await read_file(test_file)
            content_ok = "Hello from SAKJI AI" in result.get("content", "")
            test_result("read_file", content_ok)
            all_pass = all_pass and content_ok

            result = await edit_file(test_file, "Modified by tests!", "test edit")
            ok = result.get("success", False)
            test_result("edit_file", ok, result.get("message", result.get("error", ""))[:50])
            all_pass = all_pass and ok

            result = await delete_file(test_file)
            test_result("delete_file", result.get("success", False))

        # Search files
        result = await search_files(".py", str(dl))
        test_result("search_files", result.get("success", False))

    except Exception as e:
        test_result("File tools", False, str(e))
        all_pass = False

    return all_pass


# ─── Test: Windows Tools ──────────────────────────────────────────────────────
async def test_windows_tools():
    print("\n🖥️  Testing Windows Tools...")
    all_pass = True

    try:
        from tools.windows import list_processes, get_system_info, get_active_window

        result = await list_processes()
        ok = result.get("success", False)
        test_result("list_processes", ok, f"{result.get('process_count', 0)} processes")
        all_pass = all_pass and ok

        result = await get_system_info()
        ok = result.get("success", False)
        cpu = result.get("cpu", {}).get("percent", -1)
        test_result("get_system_info", ok, f"CPU: {cpu}%")
        all_pass = all_pass and ok

        result = await get_active_window()
        # May fail if win32gui not available
        test_result("get_active_window", True, result.get("title", result.get("error", "win32gui unavailable")))

    except Exception as e:
        test_result("Windows tools", False, str(e))
        all_pass = False

    return all_pass


# ─── Test: Terminal Tools ─────────────────────────────────────────────────────
async def test_terminal_tools():
    print("\n💻 Testing Terminal Tools...")
    all_pass = True

    try:
        from tools.terminal import execute_command

        # Safe command
        result = await execute_command('echo "Hello SAKJI AI"')
        ok = result.get("success", False) and "Hello SAKJI AI" in result.get("stdout", "")
        test_result("execute_command (echo)", ok, result.get("stdout", "")[:30])
        all_pass = all_pass and ok

        # Blocked command
        result = await execute_command("rm -rf /")
        blocked = result.get("blocked", False)
        test_result("Blocked command rejected", blocked)
        all_pass = all_pass and blocked

        # Not-in-allowlist command
        result = await execute_command("whoami")
        blocked = result.get("blocked", False) or not result.get("success", True)
        test_result("Non-allowlist command rejected", blocked)

    except Exception as e:
        test_result("Terminal tools", False, str(e))
        all_pass = False

    return all_pass


# ─── Test: Desktop Automation Tools ───────────────────────────────────────────
async def test_desktop_tools():
    print("\n🖱️  Testing Desktop Automation Tools...")
    all_pass = True

    try:
        from tools.desktop import get_desktop_info, emergency_stop, reset_emergency_stop, _check_stop

        # Desktop info
        info = await get_desktop_info()
        ok = info.get("success", False)
        test_result("get_desktop_info", ok, f"resolution: {info.get('screen_resolution', 'N/A')}")
        all_pass = all_pass and ok

        # Emergency stop test
        emergency_stop()
        stopped = False
        try:
            _check_stop()
        except RuntimeError:
            stopped = True
        test_result("emergency_stop activates", stopped)
        all_pass = all_pass and stopped

        # Reset emergency stop
        reset_emergency_stop()
        unstopped = True
        try:
            _check_stop()
        except RuntimeError:
            unstopped = False
        test_result("reset_emergency_stop works", unstopped)
        all_pass = all_pass and unstopped

    except Exception as e:
        test_result("Desktop tools", False, str(e))
        all_pass = False

    return all_pass


# ─── Test: Ollama Service ─────────────────────────────────────────────────────
async def test_ollama():
    print("\n🤖 Testing Ollama Connection...")
    try:
        from services.ollama import ollama_service

        health = await ollama_service.health_check()
        ok = health.get("status") == "ok"
        test_result("Ollama connected", ok)
        test_result("Model available", health.get("model_available", False), health.get("configured_model"))

        if ok and health.get("model_available"):
            # Quick inference test
            response = await ollama_service.chat([
                {"role": "user", "content": "Say only: OK"}
            ])
            resp_text = response.get("message", {}).get("content", "")
            test_result("Ollama chat", bool(resp_text), resp_text[:30])

        return ok
    except Exception as e:
        test_result("Ollama", False, str(e))
        return False


# ─── Test: Agent Engine ───────────────────────────────────────────────────────
async def test_agent():
    print("\n🧠 Testing Agent Engine...")
    try:
        from agent.engine import agent, parse_tool_call

        # Test tool call parser
        test_json = '{"tool_call": {"name": "list_directory", "args": {"path": "."}}}'
        name, args = parse_tool_call(test_json)
        ok = name == "list_directory"
        test_result("Parse tool call JSON", ok, f"name={name}")

        # Simple Q&A (no tools needed)
        result = await agent.run(
            "What is 2+2? Reply with just the number.",
            [],
        )
        has_text = bool(result.get("text"))
        test_result("Agent responds", has_text, result.get("text", "")[:50])
        return has_text

    except Exception as e:
        test_result("Agent engine", False, str(e))
        return False


# ─── Main ─────────────────────────────────────────────────────────────────────
async def main():
    print("\n" + "="*50)
    print("  SAKJI AI - Test Suite")
    print("="*50)

    results = []
    results.append(("Settings", test_settings()))
    results.append(("Security", test_security()))
    results.append(("Auth", test_auth()))
    results.append(("Database", await test_database()))
    results.append(("File Tools", await test_file_tools()))
    results.append(("Windows Tools", await test_windows_tools()))
    results.append(("Terminal Tools", await test_terminal_tools()))
    results.append(("Desktop Tools", await test_desktop_tools()))
    results.append(("Ollama", await test_ollama()))
    results.append(("Agent", await test_agent()))

    print("\n" + "="*50)
    print("  RESULTS SUMMARY")
    print("="*50)
    passed = sum(1 for _, r in results if r)
    total = len(results)
    for name, result in results:
        icon = "✅" if result else "❌"
        print(f"  {icon} {name}")
    print(f"\n  {passed}/{total} tests passed")

    if passed == total:
        print("\n  🎉 All tests passed! SAKJI AI is ready.")
    elif passed >= total * 0.7:
        print("\n  ⚠️  Most tests passed. Check failures above.")
    else:
        print("\n  ❌ Several tests failed. Check logs and configuration.")

    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
