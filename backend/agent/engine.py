"""
MyAgent - Agent Engine
Core AI engine: manages conversation, parses tool calls, executes tools,
and streams responses. Optimized for small models like Qwen2.5:3b.
"""
import json
import logging
import re
import time
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple

from services.ollama import ollama_service, OllamaError
from agent.prompts import SYSTEM_PROMPT
from security.validator import validate_tool_args
from config.settings import settings

logger = logging.getLogger(__name__)


# ─── Tool Registry ───────────────────────────────────────────────────────────

TOOL_REGISTRY: Dict[str, callable] = {}


def register_tool(name: str, func: callable):
    TOOL_REGISTRY[name] = func


def _register_all_tools():
    """Import and register all available tools."""
    from tools.files import (
        list_directory, search_files, read_file, create_file,
        edit_file, delete_file, rename_file, copy_file, move_file,
        create_directory,
    )
    from tools.windows import (
        open_application, close_application, list_processes,
        get_active_window, take_screenshot, get_system_info,
        minimize_window, minimize_all_windows, restore_window,
    )
    from tools.terminal import execute_command, run_python_script, open_terminal
    from tools.desktop import (
        mouse_move, mouse_click, keyboard_type, keyboard_hotkey,
        scroll, switch_window, get_desktop_info, emergency_stop,
    )

    register_tool("list_directory", list_directory)
    register_tool("search_files", search_files)
    register_tool("read_file", read_file)
    register_tool("create_file", create_file)
    register_tool("edit_file", edit_file)
    register_tool("delete_file", delete_file)
    register_tool("rename_file", rename_file)
    register_tool("copy_file", copy_file)
    register_tool("move_file", move_file)
    register_tool("create_directory", create_directory)

    register_tool("open_application", open_application)
    register_tool("close_application", close_application)
    register_tool("minimize_window", minimize_window)
    register_tool("minimize_all_windows", minimize_all_windows)
    register_tool("restore_window", restore_window)
    register_tool("list_processes", list_processes)
    register_tool("get_active_window", get_active_window)
    register_tool("take_screenshot", take_screenshot)
    register_tool("get_system_info", get_system_info)

    register_tool("execute_command", execute_command)
    register_tool("run_python_script", run_python_script)
    register_tool("open_terminal", open_terminal)

    register_tool("mouse_move", mouse_move)
    register_tool("mouse_click", mouse_click)
    register_tool("keyboard_type", keyboard_type)
    register_tool("keyboard_hotkey", keyboard_hotkey)
    register_tool("scroll", scroll)
    register_tool("switch_window", switch_window)
    register_tool("get_desktop_info", get_desktop_info)
    register_tool("emergency_stop", lambda: (emergency_stop(), {"success": True, "message": "Emergency stop activated"})[-1])


# ─── Tool Call Parser ─────────────────────────────────────────────────────────

def parse_tool_call(text: str) -> Optional[Tuple[str, Dict]]:
    """
    Extract a tool call from the model's response.
    Handles multiple response formats robustly.
    """
    # Strategy 1: Look for JSON block with tool_call key
    patterns = [
        r'\{["\']tool_call["\']\s*:\s*\{[^{}]*\{[^{}]*\}[^{}]*\}\s*\}',
        r'\{["\']tool_call["\']\s*:\s*\{.*?\}\s*\}',
        r'```json\s*(\{.*?\})\s*```',
        r'```\s*(\{.*?\})\s*```',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text, re.DOTALL)
        for match in matches:
            try:
                data = json.loads(match)
                if "tool_call" in data and data["tool_call"]:
                    tc = data["tool_call"]
                    if "name" in tc:
                        return tc["name"], tc.get("args", tc.get("arguments", {}))
            except json.JSONDecodeError:
                pass

    # Strategy 2: Look for any JSON object with "name" key that matches tool names
    json_blocks = re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)?\}', text, re.DOTALL)
    for block in json_blocks:
        try:
            data = json.loads(block)
            if "name" in data and data["name"] in TOOL_REGISTRY:
                return data["name"], data.get("args", data.get("arguments", {}))
            if "tool_call" in data:
                tc = data["tool_call"]
                if isinstance(tc, dict) and "name" in tc:
                    return tc["name"], tc.get("args", {})
        except json.JSONDecodeError:
            pass

    # Strategy 3: Look for specific tool names mentioned with arguments
    for tool_name in TOOL_REGISTRY.keys():
        if f'"{tool_name}"' in text or f"'{tool_name}'" in text:
            # Try to find accompanying args
            pattern = rf'["\']?{re.escape(tool_name)}["\']?\s*[,:]?\s*\{{([^}}]*)\}}'
            match = re.search(pattern, text, re.DOTALL)
            if match:
                try:
                    args_str = "{" + match.group(1) + "}"
                    args = json.loads(args_str)
                    return tool_name, args
                except json.JSONDecodeError:
                    return tool_name, {}

    return None


def clean_response_text(text: str) -> str:
    """Remove tool call JSON blocks from the response text."""
    # Remove JSON code blocks
    text = re.sub(r'```json\s*\{.*?\}\s*```', '', text, flags=re.DOTALL)
    text = re.sub(r'```\s*\{.*?\}\s*```', '', text, flags=re.DOTALL)
    # Remove inline JSON tool calls
    text = re.sub(r'\{"tool_call".*?\}\}', '', text, flags=re.DOTALL)
    return text.strip()


# ─── Agent Engine ─────────────────────────────────────────────────────────────

class AgentEngine:
    def __init__(self):
        self.tools_registered = False

    def _ensure_tools(self):
        if not self.tools_registered:
            _register_all_tools()
            self.tools_registered = True

    def _build_messages(
        self,
        history: List[Dict],
        user_message: str,
        max_messages: int = None,
    ) -> List[Dict]:
        """Build the messages list for Ollama, keeping within context limits."""
        max_messages = max_messages or settings.max_context_messages

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Keep recent history
        recent_history = history[-(max_messages * 2):]
        messages.extend(recent_history)

        messages.append({"role": "user", "content": user_message})
        return messages

    async def _execute_tool(
        self, tool_name: str, args: Dict
    ) -> Dict[str, Any]:
        """Execute a tool and return its result."""
        self._ensure_tools()

        if tool_name not in TOOL_REGISTRY:
            return {
                "success": False,
                "error": f"Unknown tool: '{tool_name}'. Available: {list(TOOL_REGISTRY.keys())}",
            }

        # Validate args
        try:
            safe_args = validate_tool_args(tool_name, args)
        except ValueError as e:
            return {"success": False, "error": f"Invalid arguments: {e}"}

        # Execute
        start = time.monotonic()
        try:
            func = TOOL_REGISTRY[tool_name]
            if safe_args:
                result = await func(**safe_args)
            else:
                result = await func()
            elapsed = (time.monotonic() - start) * 1000
            if isinstance(result, dict):
                result["_execution_ms"] = round(elapsed, 1)
            return result
        except TypeError as e:
            return {"success": False, "error": f"Tool argument error: {e}"}
        except Exception as e:
            logger.exception(f"Tool {tool_name} raised exception")
            return {"success": False, "error": f"Tool execution failed: {e}"}

    def _format_tool_result_for_llm(self, tool_name: str, result: Dict) -> str:
        """Format tool result into a concise string for the LLM context."""
        if not result.get("success", False):
            return f"[Tool '{tool_name}' FAILED: {result.get('error', 'Unknown error')}]"

        # Exclude heavy fields from LLM context
        lightweight = {k: v for k, v in result.items()
                      if k not in ("image_base64", "_execution_ms")
                      and not (isinstance(v, str) and len(v) > 3000)}

        # Truncate long content
        if "content" in lightweight and len(lightweight.get("content", "")) > 2000:
            lightweight["content"] = lightweight["content"][:2000] + "\n...[truncated]"

        return f"[Tool '{tool_name}' result: {json.dumps(lightweight, indent=2, default=str)}]"

    async def run(
        self,
        user_message: str,
        conversation_history: List[Dict],
        on_text: Optional[callable] = None,
        on_tool_start: Optional[callable] = None,
        on_tool_end: Optional[callable] = None,
    ) -> Dict[str, Any]:
        """
        Main agent loop:
        1. Send message to LLM
        2. Parse tool calls from response
        3. Execute tools
        4. Feed results back to LLM
        5. Return final response

        Returns dict with: text, tool_calls, tool_results
        """
        self._ensure_tools()

        messages = self._build_messages(conversation_history, user_message)
        all_tool_calls = []
        all_tool_results = []
        final_text = ""
        max_iterations = settings.max_tool_calls_per_turn

        for iteration in range(max_iterations + 1):
            try:
                response = await ollama_service.chat(messages)
            except OllamaError as e:
                return {
                    "text": f"Error: Could not connect to the AI model ({e}).",
                    "tool_calls": all_tool_calls,
                    "tool_results": all_tool_results,
                    "error": str(e),
                }

            assistant_text = response.get("message", {}).get("content", "")

            # Check for tool call
            tool_call = parse_tool_call(assistant_text)

            if tool_call:
                tool_name, tool_args = tool_call
                all_tool_calls.append({"name": tool_name, "args": tool_args})

                # Notify caller
                if on_tool_start:
                    await on_tool_start(tool_name, tool_args)

                # Execute tool
                result = await self._execute_tool(tool_name, tool_args)
                all_tool_results.append({"tool": tool_name, "result": result})

                if on_tool_end:
                    await on_tool_end(tool_name, result)

                # Add to message history for next iteration
                messages.append({"role": "assistant", "content": assistant_text})
                tool_result_text = self._format_tool_result_for_llm(tool_name, result)
                messages.append({"role": "user", "content": tool_result_text})

                # Continue loop to get LLM interpretation of result
                continue

            else:
                # No tool call - this is the final response
                final_text = clean_response_text(assistant_text)
                break

        else:
            final_text = "I've completed the requested operations. Let me know if you need anything else."

        return {
            "text": final_text,
            "tool_calls": all_tool_calls,
            "tool_results": all_tool_results,
        }

    async def stream(
        self,
        user_message: str,
        conversation_history: List[Dict],
    ) -> AsyncIterator[Dict]:
        """
        Streaming version of run().
        Yields dicts with 'type' field:
        - {"type": "text", "content": "..."}
        - {"type": "tool_start", "name": "...", "args": {...}}
        - {"type": "tool_end", "name": "...", "result": {...}}
        - {"type": "done", "text": "...", "tool_calls": [...]}
        """
        self._ensure_tools()
        messages = self._build_messages(conversation_history, user_message)
        all_tool_calls = []
        all_tool_results = []
        accumulated_text = []
        max_iterations = settings.max_tool_calls_per_turn

        for iteration in range(max_iterations + 1):
            # Stream the response
            full_response = ""
            try:
                async for chunk in ollama_service.chat_stream(messages):
                    full_response += chunk
                    # Don't stream JSON tool calls - wait for complete response
                    if not any(tc in full_response for tc in ['"tool_call"', 'tool_call']):
                        yield {"type": "text", "content": chunk}
                    else:
                        # Might be a tool call - buffer it
                        pass
            except OllamaError as e:
                yield {"type": "error", "content": str(e)}
                return

            # Check for tool call in full response
            tool_call = parse_tool_call(full_response)

            if tool_call:
                tool_name, tool_args = tool_call
                all_tool_calls.append({"name": tool_name, "args": tool_args})

                yield {"type": "tool_start", "name": tool_name, "args": tool_args}

                result = await self._execute_tool(tool_name, tool_args)
                all_tool_results.append({"tool": tool_name, "result": result})

                yield {"type": "tool_end", "name": tool_name, "result": result}

                messages.append({"role": "assistant", "content": full_response})
                tool_result_text = self._format_tool_result_for_llm(tool_name, result)
                messages.append({"role": "user", "content": tool_result_text})

                # Clear text buffer for next iteration
                full_response = ""
                continue

            else:
                # Final text
                clean_text = clean_response_text(full_response)
                accumulated_text.append(clean_text)
                break

        yield {
            "type": "done",
            "text": " ".join(accumulated_text),
            "tool_calls": all_tool_calls,
            "tool_results": all_tool_results,
        }


# Global instance
agent = AgentEngine()
