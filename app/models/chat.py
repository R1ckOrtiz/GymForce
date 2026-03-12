from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ChatThread(Base):
    __tablename__ = "chat_threads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    participant_one_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    participant_two_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    created_by_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    participant_one = relationship("User", foreign_keys=[participant_one_id], back_populates="chat_threads_as_participant_one")
    participant_two = relationship("User", foreign_keys=[participant_two_id], back_populates="chat_threads_as_participant_two")
    created_by = relationship("User", foreign_keys=[created_by_id], back_populates="chat_threads_created")
    messages = relationship("ChatMessage", back_populates="thread", cascade="all, delete-orphan", order_by="ChatMessage.created_at")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    thread_id: Mapped[int] = mapped_column(ForeignKey("chat_threads.id"), nullable=False, index=True)
    sender_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    thread = relationship("ChatThread", back_populates="messages")
    sender = relationship("User", back_populates="chat_messages")

