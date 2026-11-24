"""
SAKJI AI - Database Models (SQLAlchemy async)
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, Float, JSON
)
from sqlalchemy.ext.asyncio import AsyncAttrs, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from config.settings import settings


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), default="New Conversation")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_deleted = Column(Boolean, default=False)
    metadata_ = Column("metadata", JSON, default={})


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, index=True, nullable=False)
    role = Column(String(20), nullable=False)  # user | assistant | tool | system
    content = Column(Text, nullable=False)
    tool_calls = Column(JSON, default=None)   # list of tool call dicts
    tool_results = Column(JSON, default=None) # list of tool result dicts
    created_at = Column(DateTime, default=datetime.utcnow)
    tokens_used = Column(Integer, default=0)


class ToolCallLog(Base):
    __tablename__ = "tool_call_logs"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, index=True, nullable=True)
    message_id = Column(Integer, index=True, nullable=True)
    tool_name = Column(String(100), nullable=False)
    arguments = Column(JSON, default={})
    result = Column(JSON, default={})
    success = Column(Boolean, default=True)
    error_message = Column(Text, default=None)
    execution_time_ms = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    requires_confirmation = Column(Boolean, default=False)
    confirmed = Column(Boolean, default=False)


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(100), nullable=False)
    details = Column(JSON, default={})
    ip_address = Column(String(50), default="")
    user_agent = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    success = Column(Boolean, default=True)


# Async engine setup
engine = create_async_engine(settings.database_url, echo=settings.debug)
async_session = async_sessionmaker(engine, expire_on_commit=False)


async def init_db():
    """Create all tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    """FastAPI dependency for database sessions."""
    async with async_session() as session:
        yield session
