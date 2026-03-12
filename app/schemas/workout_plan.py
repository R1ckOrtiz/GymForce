from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.exercise import ExerciseRead
from app.schemas.user import UserRead


class WorkoutPlanItemCreate(BaseModel):
    exercise_id: int
    item_order: int = Field(default=1, ge=1)
    sets: int = Field(ge=1, le=20)
    reps: int = Field(ge=1, le=200)
    rest_seconds: int = Field(default=60, ge=0, le=1200)


class WorkoutPlanCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    member_id: str
    coach_id: str | None = None
    notes: str | None = Field(default=None, max_length=3000)
    items: list[WorkoutPlanItemCreate] = Field(min_length=1)


class WorkoutPlanItemRead(BaseModel):
    id: int
    exercise: ExerciseRead
    item_order: int
    sets: int
    reps: int
    rest_seconds: int

    model_config = ConfigDict(from_attributes=True)


class WorkoutPlanRead(BaseModel):
    id: int
    title: str
    notes: str | None
    is_active: bool
    created_at: datetime
    member: UserRead
    coach: UserRead
    items: list[WorkoutPlanItemRead]

    model_config = ConfigDict(from_attributes=True)

