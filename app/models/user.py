from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class UserRole(str, Enum):
    admin = "admin"
    coach = "coach"
    member = "member"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), default=UserRole.member, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    assigned_plans_as_member = relationship(
        "WorkoutPlan",
        back_populates="member",
        foreign_keys="WorkoutPlan.member_id",
    )
    assigned_plans_as_coach = relationship(
        "WorkoutPlan",
        back_populates="coach",
        foreign_keys="WorkoutPlan.coach_id",
    )
    sessions = relationship("WorkoutSession", back_populates="member")
    metrics = relationship("BodyMetric", back_populates="member")
    chat_threads_as_participant_one = relationship(
        "ChatThread",
        back_populates="participant_one",
        foreign_keys="ChatThread.participant_one_id",
    )
    chat_threads_as_participant_two = relationship(
        "ChatThread",
        back_populates="participant_two",
        foreign_keys="ChatThread.participant_two_id",
    )
    chat_threads_created = relationship(
        "ChatThread",
        back_populates="created_by",
        foreign_keys="ChatThread.created_by_id",
    )
    chat_messages = relationship("ChatMessage", back_populates="sender")
