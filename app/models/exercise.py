from enum import Enum

from sqlalchemy import Enum as SAEnum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ExerciseDifficulty(str, Enum):
    beginner = "beginner"
    intermediate = "intermediate"
    advanced = "advanced"


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    muscle_group: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[ExerciseDifficulty] = mapped_column(
        SAEnum(ExerciseDifficulty),
        default=ExerciseDifficulty.beginner,
        nullable=False,
    )

    plan_items = relationship("WorkoutPlanItem", back_populates="exercise")
    session_items = relationship("WorkoutSessionItem", back_populates="exercise")

