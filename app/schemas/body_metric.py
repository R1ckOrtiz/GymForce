from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class BodyMetricCreate(BaseModel):
    member_id: str | None = None
    measured_at: date = Field(default_factory=date.today)
    weight_kg: float = Field(gt=0, le=500)
    body_fat_pct: float | None = Field(default=None, ge=0, le=80)
    muscle_mass_kg: float | None = Field(default=None, ge=0, le=300)
    notes: str | None = Field(default=None, max_length=2000)


class BodyMetricRead(BaseModel):
    id: int
    member_id: str
    measured_at: date
    weight_kg: float
    body_fat_pct: float | None
    muscle_mass_kg: float | None
    notes: str | None

    model_config = ConfigDict(from_attributes=True)


class DashboardSummary(BaseModel):
    sessions_last_30_days: int
    completed_sessions_last_30_days: int
    adherence_pct_last_30_days: float
    last_weight_kg: float | None
    weight_change_30_days: float | None

