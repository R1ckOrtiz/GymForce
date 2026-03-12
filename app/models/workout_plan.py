from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class WorkoutPlan(Base):
    __tablename__ = "workout_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    member_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    coach_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    member = relationship("User", back_populates="assigned_plans_as_member", foreign_keys=[member_id])
    coach = relationship("User", back_populates="assigned_plans_as_coach", foreign_keys=[coach_id])
    items = relationship(
        "WorkoutPlanItem",
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="WorkoutPlanItem.item_order",
    )
    sessions = relationship("WorkoutSession", back_populates="plan")


class WorkoutPlanItem(Base):
    __tablename__ = "workout_plan_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("workout_plans.id"), nullable=False, index=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"), nullable=False)
    item_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    sets: Mapped[int] = mapped_column(Integer, nullable=False)
    reps: Mapped[int] = mapped_column(Integer, nullable=False)
    rest_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=60)

    plan = relationship("WorkoutPlan", back_populates="items")
    exercise = relationship("Exercise", back_populates="plan_items")

