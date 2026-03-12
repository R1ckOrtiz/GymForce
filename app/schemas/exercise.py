from pydantic import BaseModel, ConfigDict, Field

from app.models.exercise import ExerciseDifficulty


class ExerciseBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    muscle_group: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    difficulty: ExerciseDifficulty = ExerciseDifficulty.beginner


class ExerciseCreate(ExerciseBase):
    pass


class ExerciseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    muscle_group: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    difficulty: ExerciseDifficulty | None = None


class ExerciseRead(ExerciseBase):
    id: int

    model_config = ConfigDict(from_attributes=True)

