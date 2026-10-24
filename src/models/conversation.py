"""Conversation and message models for WhatsApp/SendPulse."""

from sqlalchemy import String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class Conversation(Base):
    """Chat sessions from WhatsApp/SendPulse."""

    __tablename__ = "conversations"

    conversation_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.customer_id"), nullable=True)
    platform: Mapped[str] = mapped_column(String(20), nullable=False)  # whatsapp, sendpulse, telegram
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    message_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")  # ACTIVE, CLOSED, ARCHIVED
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Conversation {self.conversation_id}>"


class Message(Base):
    """Individual messages within conversations."""

    __tablename__ = "messages"

    message_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(100), ForeignKey("conversations.conversation_id"), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # INBOUND, OUTBOUND
    sender: Mapped[str] = mapped_column(String(50), nullable=False)  # CUSTOMER, MANAGER, SYSTEM
    raw_text: Mapped[str] = mapped_column(String, nullable=False)
    media_type: Mapped[str] = mapped_column(String(20), default="TEXT")  # TEXT, IMAGE, AUDIO, VIDEO, DOCUMENT
    media_ref: Mapped[str] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Message {self.message_id}>"
