from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.workout_session import SessionStatus
from app.schemas.exercise import ExerciseRead
from app.schemas.user import UserRead


class WorkoutSessionItemCreate(BaseModel):
    exercise_id: int
    item_order: int = Field(default=1, ge=1)
    planned_sets: int | None = Field(default=None, ge=1, le=20)
    planned_reps: int | None = Field(default=None, ge=1, le=200)


class WorkoutSessionStartCreate(BaseModel):
    member_id: str | None = None
    plan_id: int | None = None
    notes: str | None = Field(default=None, max_length=2000)
    items: list[WorkoutSessionItemCreate] = Field(default_factory=list)


class WorkoutSessionCompleteUpdate(BaseModel):
    perceived_exertion: int | None = Field(default=None, ge=1, le=10)
    notes: str | None = Field(default=None, max_length=2000)


class WorkoutSessionItemUpdate(BaseModel):
    item_order: int = Field(ge=1)
    actual_sets: int | None = Field(default=None, ge=1, le=20)
    actual_reps: int | None = Field(default=None, ge=1, le=300)
    load_kg: float | None = Field(default=None, ge=0)


class WorkoutSessionItemRead(BaseModel):
    id: int
    exercise: ExerciseRead
    item_order: int
    planned_sets: int | None
    planned_reps: int | None
    actual_sets: int | None
    actual_reps: int | None
    load_kg: float | None

    model_config = ConfigDict(from_attributes=True)


class WorkoutSessionRead(BaseModel):
    id: int
    member: UserRead
    plan_id: int | None
    status: SessionStatus
    started_at: datetime
    ended_at: datetime | None
    perceived_exertion: int | None
    notes: str | None
    items: list[WorkoutSessionItemRead]

    model_config = ConfigDict(from_attributes=True)

