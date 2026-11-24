"""
SAKJI AI - FastAPI Main Application
Production-ready backend with WebSocket streaming.
"""
import asyncio
import json
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from typing import List, Optional

import uvicorn
from fastapi import (
    Depends, FastAPI, HTTPException, Query, Request,
    WebSocket, WebSocketDisconnect, status
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Add backend to sys.path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import settings
from database.models import init_db, get_db
from database.repository import (
    ConversationRepository, MessageRepository,
    ToolCallLogRepository, AuditRepository, PreferenceRepository,
)
from security.authentication import (
    authenticate_user, create_access_token, get_current_user,
    validate_ws_token, Token,
)
from services.ollama import ollama_service, OllamaError
from agent.engine import agent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("🚀 SAKJI AI Backend starting...")

    # Init database
    await init_db()
    logger.info("✅ Database initialized")

    # Test Ollama connection
    try:
        health = await ollama_service.health_check()
        if health["model_available"]:
            logger.info(f"✅ Ollama connected - Model: {settings.ollama_model}")
        else:
            logger.warning(f"⚠️ Ollama connected but model '{settings.ollama_model}' not found. Available: {health['available_models']}")
    except OllamaError as e:
        logger.error(f"❌ Ollama not available: {e}")

    yield

    logger.info("👋 SAKJI AI Backend shutting down...")


# ─── App Init ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="SAKJI AI",
    description="Personal AI Computer Assistant",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ─── Pydantic Models ──────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None


class ChatResponse(BaseModel):
    text: str
    conversation_id: int
    message_id: int
    tool_calls: list = []
    tool_results: list = []


class ConversationCreate(BaseModel):
    title: Optional[str] = "New Conversation"


class ConfirmationRequest(BaseModel):
    confirmed: bool
    pending_action: dict


class SettingsUpdate(BaseModel):
    ollama_url: Optional[str] = None
    ollama_model: Optional[str] = None
    ollama_temperature: Optional[float] = None
    allowed_directories: Optional[List[str]] = None


# ─── Auth Routes ──────────────────────────────────────────────────────────────

@app.post("/api/auth/token", response_model=Token, tags=["auth"])
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Obtain JWT access token."""
    if not authenticate_user(form_data.username, form_data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(
        data={"sub": form_data.username},
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )
    return {"access_token": token, "token_type": "bearer"}


@app.get("/api/auth/me", tags=["auth"])
async def get_me(current_user: str = Depends(get_current_user)):
    return {"username": current_user, "status": "authenticated"}


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/api/health", tags=["system"])
async def health_check():
    """Check system health."""
    ollama_status = {}
    try:
        ollama_status = await ollama_service.health_check()
    except Exception as e:
        ollama_status = {"status": "error", "error": str(e)}

    return {
        "status": "ok",
        "version": settings.app_version,
        "ollama": ollama_status,
    }


@app.get("/api/system/info", tags=["system"])
async def system_info(current_user: str = Depends(get_current_user)):
    """Get PC system information."""
    from tools.windows import get_system_info
    return await get_system_info()


@app.post("/api/system/emergency-stop", tags=["system"])
async def activate_emergency_stop(current_user: str = Depends(get_current_user)):
    """Activate emergency stop - halts all desktop automation."""
    from tools.desktop import emergency_stop
    emergency_stop()
    return {"success": True, "message": "Emergency stop activated"}


@app.post("/api/system/reset-stop", tags=["system"])
async def reset_stop(current_user: str = Depends(get_current_user)):
    """Reset emergency stop flag."""
    from tools.desktop import reset_emergency_stop
    reset_emergency_stop()
    return {"success": True, "message": "Emergency stop reset"}


# ─── Conversations ────────────────────────────────────────────────────────────

@app.post("/api/conversations", tags=["conversations"])
async def create_conversation(
    body: ConversationCreate,
    db=Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    repo = ConversationRepository(db)
    conv = await repo.create(title=body.title)
    return {"id": conv.id, "title": conv.title, "created_at": conv.created_at}


@app.get("/api/conversations", tags=["conversations"])
async def list_conversations(
    db=Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    repo = ConversationRepository(db)
    convs = await repo.list_all()
    return [
        {"id": c.id, "title": c.title, "created_at": c.created_at, "updated_at": c.updated_at}
        for c in convs
    ]


@app.delete("/api/conversations/{conv_id}", tags=["conversations"])
async def delete_conversation(
    conv_id: int,
    db=Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    conv_repo = ConversationRepository(db)
    msg_repo = MessageRepository(db)
    await conv_repo.soft_delete(conv_id)
    await msg_repo.delete_by_conversation(conv_id)
    return {"success": True}


@app.get("/api/conversations/{conv_id}/messages", tags=["conversations"])
async def get_messages(
    conv_id: int,
    db=Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    repo = MessageRepository(db)
    messages = await repo.get_by_conversation(conv_id)
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "tool_calls": m.tool_calls,
            "tool_results": m.tool_results,
            "created_at": m.created_at,
        }
        for m in messages
    ]


# ─── Chat ─────────────────────────────────────────────────────────────────────

@app.post("/api/chat", response_model=ChatResponse, tags=["chat"])
async def chat(
    request: ChatRequest,
    db=Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Send a message and get a response (non-streaming)."""
    # Get or create conversation
    conv_repo = ConversationRepository(db)
    msg_repo = MessageRepository(db)

    if request.conversation_id:
        conv = await conv_repo.get(request.conversation_id)
        if not conv:
            raise HTTPException(404, "Conversation not found")
    else:
        conv = await conv_repo.create()

    # Save user message
    user_msg = await msg_repo.create(
        conversation_id=conv.id,
        role="user",
        content=request.message,
    )

    # Get conversation history
    history = await msg_repo.get_by_conversation(conv.id, limit=settings.max_context_messages * 2)
    ollama_history = [
        {"role": m.role, "content": m.content}
        for m in history[:-1]  # Exclude the message we just added
        if m.role in ("user", "assistant")
    ]

    # Run agent
    result = await agent.run(
        user_message=request.message,
        conversation_history=ollama_history,
    )

    # Save assistant response
    assistant_msg = await msg_repo.create(
        conversation_id=conv.id,
        role="assistant",
        content=result["text"],
        tool_calls=result.get("tool_calls"),
        tool_results=result.get("tool_results"),
    )

    # Log tool calls
    tool_log_repo = ToolCallLogRepository(db)
    for tc, tr in zip(result.get("tool_calls", []), result.get("tool_results", [])):
        await tool_log_repo.log(
            tool_name=tc["name"],
            arguments=tc.get("args", {}),
            result=tr.get("result", {}),
            success=tr.get("result", {}).get("success", False),
            execution_time_ms=tr.get("result", {}).get("_execution_ms", 0),
            conversation_id=conv.id,
            message_id=assistant_msg.id,
        )

    # Update conversation title from first message
    if len(history) <= 1:
        title = request.message[:50] + ("..." if len(request.message) > 50 else "")
        await conv_repo.update_title(conv.id, title)
    else:
        await conv_repo.touch(conv.id)

    return ChatResponse(
        text=result["text"],
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        tool_calls=result.get("tool_calls", []),
        tool_results=result.get("tool_results", []),
    )


# ─── WebSocket Streaming Chat ─────────────────────────────────────────────────

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket, token: str = Query(...)):
    """WebSocket endpoint for streaming chat."""
    username = validate_ws_token(token)
    if not username:
        await websocket.close(code=4001, reason="Unauthorized")
        return

    await websocket.accept()
    logger.info(f"WebSocket connected: {username}")

    # DB session for this connection
    from database.models import async_session
    async with async_session() as db:
        conv_repo = ConversationRepository(db)
        msg_repo = MessageRepository(db)
        tool_log_repo = ToolCallLogRepository(db)

        try:
            while True:
                # Receive message
                data = await websocket.receive_json()
                user_message = data.get("message", "").strip()
                conversation_id = data.get("conversation_id")

                if not user_message:
                    continue

                # Get or create conversation
                if conversation_id:
                    conv = await conv_repo.get(conversation_id)
                    if not conv:
                        conv = await conv_repo.create()
                else:
                    conv = await conv_repo.create()

                # Save user message
                await msg_repo.create(
                    conversation_id=conv.id,
                    role="user",
                    content=user_message,
                )

                # Get history
                history = await msg_repo.get_by_conversation(
                    conv.id, limit=settings.max_context_messages * 2
                )
                ollama_history = [
                    {"role": m.role, "content": m.content}
                    for m in history[:-1]
                    if m.role in ("user", "assistant")
                ]

                # Send conversation ID to client
                await websocket.send_json({
                    "type": "conversation_id",
                    "conversation_id": conv.id,
                })

                # Stream agent response
                full_text = ""
                tool_calls = []
                tool_results = []

                async for event in agent.stream(user_message, ollama_history):
                    await websocket.send_json(event)

                    if event["type"] == "text":
                        full_text += event["content"]
                    elif event["type"] == "tool_start":
                        tool_calls.append({"name": event["name"], "args": event["args"]})
                    elif event["type"] == "tool_end":
                        tool_results.append({"tool": event["name"], "result": event["result"]})
                    elif event["type"] == "done":
                        full_text = event.get("text", full_text)
                        tool_calls = event.get("tool_calls", tool_calls)
                        tool_results = event.get("tool_results", tool_results)

                # Save assistant message
                assistant_msg = await msg_repo.create(
                    conversation_id=conv.id,
                    role="assistant",
                    content=full_text,
                    tool_calls=tool_calls,
                    tool_results=tool_results,
                )

                # Log tool calls
                for tc, tr in zip(tool_calls, tool_results):
                    await tool_log_repo.log(
                        tool_name=tc["name"],
                        arguments=tc.get("args", {}),
                        result=tr.get("result", {}),
                        success=tr.get("result", {}).get("success", False),
                        execution_time_ms=tr.get("result", {}).get("_execution_ms", 0),
                        conversation_id=conv.id,
                        message_id=assistant_msg.id,
                    )

                # Update title
                if len(history) <= 1:
                    title = user_message[:50] + ("..." if len(user_message) > 50 else "")
                    await conv_repo.update_title(conv.id, title)

        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected: {username}")
        except Exception as e:
            logger.exception(f"WebSocket error: {e}")
            try:
                await websocket.send_json({"type": "error", "content": str(e)})
            except Exception:
                pass


# ─── Tools ────────────────────────────────────────────────────────────────────

@app.get("/api/tools", tags=["tools"])
async def list_tools(current_user: str = Depends(get_current_user)):
    """List all available tools."""
    from agent.engine import TOOL_REGISTRY, _register_all_tools
    if not agent.tools_registered:
        _register_all_tools()
        agent.tools_registered = True
    return {"tools": list(TOOL_REGISTRY.keys())}


@app.post("/api/tools/{tool_name}", tags=["tools"])
async def call_tool(
    tool_name: str,
    args: dict = {},
    db=Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Directly invoke a tool (for testing/debugging)."""
    from agent.engine import TOOL_REGISTRY, _register_all_tools
    if not agent.tools_registered:
        _register_all_tools()
        agent.tools_registered = True

    if tool_name not in TOOL_REGISTRY:
        raise HTTPException(404, f"Tool '{tool_name}' not found")

    result = await agent._execute_tool(tool_name, args)

    # Log it
    tool_log_repo = ToolCallLogRepository(db)
    await tool_log_repo.log(
        tool_name=tool_name,
        arguments=args,
        result=result,
        success=result.get("success", False),
        execution_time_ms=result.get("_execution_ms", 0),
    )
    return result


# ─── Screenshots ──────────────────────────────────────────────────────────────

@app.get("/api/screenshot", tags=["system"])
async def get_screenshot(current_user: str = Depends(get_current_user)):
    """Take and return a screenshot."""
    from tools.windows import take_screenshot
    return await take_screenshot()


# ─── Activity / Logs ──────────────────────────────────────────────────────────

@app.get("/api/activity", tags=["activity"])
async def get_activity(
    limit: int = 100,
    db=Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """Get recent tool execution logs."""
    repo = ToolCallLogRepository(db)
    logs = await repo.recent(limit)
    return [
        {
            "id": l.id,
            "tool_name": l.tool_name,
            "success": l.success,
            "execution_time_ms": l.execution_time_ms,
            "created_at": l.created_at,
            "error_message": l.error_message,
        }
        for l in logs
    ]


# ─── Settings ─────────────────────────────────────────────────────────────────

@app.get("/api/settings", tags=["settings"])
async def get_settings(current_user: str = Depends(get_current_user)):
    """Get current settings."""
    return {
        "ollama_url": settings.ollama_url,
        "ollama_model": settings.ollama_model,
        "ollama_temperature": settings.ollama_temperature,
        "allowed_directories": settings.allowed_directories,
        "allowed_applications": settings.allowed_applications,
        "max_tool_calls_per_turn": settings.max_tool_calls_per_turn,
        "command_timeout_seconds": settings.command_timeout_seconds,
        "cors_origins": settings.cors_origins,
    }


# ─── Serve Frontend (optional) ────────────────────────────────────────────────

FRONTEND_DIST = Path(__file__).parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # Do not intercept API or WebSocket routes
        if full_path.startswith("api") or full_path.startswith("ws"):
            raise HTTPException(status_code=404, detail="Not found")
        file_path = FRONTEND_DIST / full_path
        if file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(FRONTEND_DIST / "index.html")


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info",
    )
