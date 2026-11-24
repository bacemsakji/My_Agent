"""
SAKJI AI - Database Repository
Provides high-level database operations.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, desc

from database.models import Conversation, Message, ToolCallLog, UserPreference, AuditLog


class ConversationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, title: str = "New Conversation") -> Conversation:
        conv = Conversation(title=title)
        self.session.add(conv)
        await self.session.commit()
        await self.session.refresh(conv)
        return conv

    async def get(self, conv_id: int) -> Optional[Conversation]:
        result = await self.session.execute(
            select(Conversation).where(Conversation.id == conv_id, Conversation.is_deleted == False)
        )
        return result.scalar_one_or_none()

    async def list_all(self, limit: int = 50) -> List[Conversation]:
        result = await self.session.execute(
            select(Conversation)
            .where(Conversation.is_deleted == False)
            .order_by(desc(Conversation.updated_at))
            .limit(limit)
        )
        return result.scalars().all()

    async def update_title(self, conv_id: int, title: str) -> None:
        await self.session.execute(
            update(Conversation)
            .where(Conversation.id == conv_id)
            .values(title=title, updated_at=datetime.utcnow())
        )
        await self.session.commit()

    async def soft_delete(self, conv_id: int) -> None:
        await self.session.execute(
            update(Conversation)
            .where(Conversation.id == conv_id)
            .values(is_deleted=True)
        )
        await self.session.commit()

    async def touch(self, conv_id: int) -> None:
        await self.session.execute(
            update(Conversation)
            .where(Conversation.id == conv_id)
            .values(updated_at=datetime.utcnow())
        )
        await self.session.commit()


class MessageRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        conversation_id: int,
        role: str,
        content: str,
        tool_calls: Optional[List] = None,
        tool_results: Optional[List] = None,
        tokens_used: int = 0,
    ) -> Message:
        msg = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            tool_calls=tool_calls,
            tool_results=tool_results,
            tokens_used=tokens_used,
        )
        self.session.add(msg)
        await self.session.commit()
        await self.session.refresh(msg)
        return msg

    async def get_by_conversation(
        self, conversation_id: int, limit: int = 50
    ) -> List[Message]:
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .limit(limit)
        )
        return result.scalars().all()

    async def delete_by_conversation(self, conversation_id: int) -> None:
        from sqlalchemy import delete
        await self.session.execute(
            delete(Message).where(Message.conversation_id == conversation_id)
        )
        await self.session.commit()


class ToolCallLogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def log(
        self,
        tool_name: str,
        arguments: Dict,
        result: Dict,
        success: bool,
        execution_time_ms: float,
        conversation_id: Optional[int] = None,
        message_id: Optional[int] = None,
        error_message: Optional[str] = None,
        requires_confirmation: bool = False,
        confirmed: bool = False,
    ) -> ToolCallLog:
        entry = ToolCallLog(
            conversation_id=conversation_id,
            message_id=message_id,
            tool_name=tool_name,
            arguments=arguments,
            result=result,
            success=success,
            error_message=error_message,
            execution_time_ms=execution_time_ms,
            requires_confirmation=requires_confirmation,
            confirmed=confirmed,
        )
        self.session.add(entry)
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def recent(self, limit: int = 100) -> List[ToolCallLog]:
        result = await self.session.execute(
            select(ToolCallLog).order_by(desc(ToolCallLog.created_at)).limit(limit)
        )
        return result.scalars().all()


class AuditRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def log(
        self,
        action: str,
        details: Dict,
        ip_address: str = "",
        user_agent: str = "",
        success: bool = True,
    ) -> AuditLog:
        entry = AuditLog(
            action=action,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
        )
        self.session.add(entry)
        await self.session.commit()
        return entry

    async def recent(self, limit: int = 200) -> List[AuditLog]:
        result = await self.session.execute(
            select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit)
        )
        return result.scalars().all()


class PreferenceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def set(self, key: str, value: str) -> None:
        existing = await self.get(key)
        if existing:
            await self.session.execute(
                update(UserPreference)
                .where(UserPreference.key == key)
                .values(value=value, updated_at=datetime.utcnow())
            )
        else:
            self.session.add(UserPreference(key=key, value=value))
        await self.session.commit()

    async def get(self, key: str) -> Optional[str]:
        result = await self.session.execute(
            select(UserPreference).where(UserPreference.key == key)
        )
        pref = result.scalar_one_or_none()
        return pref.value if pref else None

    async def get_all(self) -> Dict[str, str]:
        result = await self.session.execute(select(UserPreference))
        return {p.key: p.value for p in result.scalars().all()}
