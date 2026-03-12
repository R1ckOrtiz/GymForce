from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserRead


class ChatThreadCreate(BaseModel):
    participant_id: str


class ChatMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=3000)


class ChatMessageRead(BaseModel):
    id: int
    sender: UserRead
    content: str
    created_at: datetime
    read_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ChatThreadRead(BaseModel):
    id: int
    participant_one: UserRead
    participant_two: UserRead
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatThreadSummary(BaseModel):
    id: int
    other_participant: UserRead
    created_at: datetime
    last_message_content: str | None
    last_message_at: datetime | None
    unread_count: int

