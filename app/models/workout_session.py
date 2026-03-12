from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SAEnum, Float, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class SessionStatus(str, Enum):
    scheduled = "scheduled"
    completed = "completed"
    missed = "missed"


class WorkoutSession(Base):
    __tablename__ = "workout_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("workout_plans.id"), nullable=True, index=True)
    status: Mapped[SessionStatus] = mapped_column(
        SAEnum(SessionStatus),
        default=SessionStatus.scheduled,
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    perceived_exertion: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    member = relationship("User", back_populates="sessions")
    plan = relationship("WorkoutPlan", back_populates="sessions")
    items = relationship(
        "WorkoutSessionItem",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="WorkoutSessionItem.item_order",
    )


class WorkoutSessionItem(Base):
    __tablename__ = "workout_session_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("workout_sessions.id"), nullable=False, index=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"), nullable=False)
    item_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    planned_sets: Mapped[int | None] = mapped_column(Integer, nullable=True)
    planned_reps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_sets: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_reps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    load_kg: Mapped[float | None] = mapped_column(Float, nullable=True)

    session = relationship("WorkoutSession", back_populates="items")
    exercise = relationship("Exercise", back_populates="session_items")

