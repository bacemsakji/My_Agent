"""
SAKJI AI - Configuration Settings
Loads from environment variables / .env file
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    # App
    app_name: str = "SAKJI AI"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")

    # Server
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8888, env="PORT")

    # Security / Auth
    secret_key: str = Field(
        default="CHANGE_ME_IN_PRODUCTION_USE_RANDOM_32_BYTE_HEX",
        env="SECRET_KEY"
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=10080, env="TOKEN_EXPIRE_MINUTES")  # 7 days

    # Admin credentials (change in .env!)
    admin_username: str = Field(default="sakji", env="ADMIN_USERNAME")
    admin_password: str = Field(default="sakji123", env="ADMIN_PASSWORD")

    # Ollama
    ollama_url: str = Field(default="http://localhost:11434", env="OLLAMA_URL")
    ollama_model: str = Field(default="qwen2.5:3b", env="OLLAMA_MODEL")
    ollama_temperature: float = Field(default=0.3, env="OLLAMA_TEMPERATURE")
    ollama_timeout: int = Field(default=120, env="OLLAMA_TIMEOUT")

    # Database
    database_url: str = Field(
        default=f"sqlite+aiosqlite:///./sakji_ai.db",
        env="DATABASE_URL"
    )

    # File security
    allowed_directories: List[str] = Field(
        default=[
            str(Path.home()),
            "C:\\",
            "D:\\",
            "E:\\",
        ],
        env="ALLOWED_DIRECTORIES"
    )
    max_file_size_mb: int = Field(default=50, env="MAX_FILE_SIZE_MB")

    # Application allowlist
    allowed_applications: List[str] = Field(
        default=[
            "notepad", "notepad++", "code", "vscode",
            "chrome", "firefox", "edge", "msedge",
            "explorer", "cmd", "powershell", "terminal",
            "calc", "mspaint", "wordpad",
            "discord", "slack", "teams",
            "spotify", "vlc",
            "git", "python",
        ],
        env="ALLOWED_APPLICATIONS"
    )

    # Terminal security
    blocked_commands: List[str] = Field(
        default=[
            "rm -rf", "del /f /s", "format",
            "reg delete", "net user", "net localgroup",
            "shutdown", "restart-computer",
            "invoke-expression", "iex", "downloadstring",
            "bypass", "unrestricted",
        ],
        env="BLOCKED_COMMANDS"
    )
    command_timeout_seconds: int = Field(default=30, env="COMMAND_TIMEOUT")

    # Automation
    require_confirmation_for: List[str] = Field(
        default=["delete_file", "edit_file", "execute_command", "mouse_click", "keyboard_type"],
        env="REQUIRE_CONFIRMATION"
    )

    # Agent
    max_tool_calls_per_turn: int = Field(default=10, env="MAX_TOOL_CALLS")
    max_context_messages: int = Field(default=20, env="MAX_CONTEXT_MESSAGES")

    # CORS origins (add your Tailscale IP here)
    cors_origins: List[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
        env="CORS_ORIGINS"
    )

    class Config:
        env_file = str(BASE_DIR / ".env")
        env_file_encoding = "utf-8"
        case_sensitive = False
        # Allow lists from env vars as comma-separated strings
        env_parse_none_str = "None"


settings = Settings()
