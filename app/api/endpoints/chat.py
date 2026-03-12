from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.chat import ChatMessage, ChatThread
from app.models.user import User
from app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageRead,
    ChatThreadCreate,
    ChatThreadRead,
    ChatThreadSummary,
)
from app.schemas.user import UserRead

router = APIRouter()


def _thread_stmt() -> Select[tuple[ChatThread]]:
    return select(ChatThread).options(
        joinedload(ChatThread.participant_one),
        joinedload(ChatThread.participant_two),
    )


def _message_stmt() -> Select[tuple[ChatMessage]]:
    return select(ChatMessage).options(joinedload(ChatMessage.sender))


def _is_participant(thread: ChatThread, user_id: str) -> bool:
    return thread.participant_one_id == user_id or thread.participant_two_id == user_id


def _other_participant(thread: ChatThread, current_user_id: str) -> User:
    return thread.participant_two if thread.participant_one_id == current_user_id else thread.participant_one


@router.get("/contacts", response_model=list[UserRead])
def list_contacts(
    limit: int = Query(default=100, ge=1, le=300),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(User)
        .where(User.id != current_user.id, User.is_active.is_(True))
        .order_by(User.full_name.asc())
        .limit(limit)
    )

    return list(db.scalars(stmt))


@router.post("/threads", response_model=ChatThreadRead)
def create_or_get_thread(
    payload: ChatThreadCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.participant_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot create chat thread with yourself")

    participant = db.get(User, payload.participant_id)
    if not participant or not participant.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participant not found")

    existing = db.execute(
        _thread_stmt().where(
            or_(
                and_(
                    ChatThread.participant_one_id == current_user.id,
                    ChatThread.participant_two_id == payload.participant_id,
                ),
                and_(
                    ChatThread.participant_one_id == payload.participant_id,
                    ChatThread.participant_two_id == current_user.id,
                ),
            )
        )
    ).scalars().unique().one_or_none()

    if existing:
        return existing

    user_ids = sorted([current_user.id, payload.participant_id])
    thread = ChatThread(
        participant_one_id=user_ids[0],
        participant_two_id=user_ids[1],
        created_by_id=current_user.id,
    )
    db.add(thread)
    db.commit()
    created = db.execute(_thread_stmt().where(ChatThread.id == thread.id)).scalars().unique().one_or_none()
    assert created is not None
    return created


@router.get("/threads", response_model=list[ChatThreadSummary])
def list_threads(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    threads = list(
        db.execute(
            _thread_stmt()
            .where(
                or_(
                    ChatThread.participant_one_id == current_user.id,
                    ChatThread.participant_two_id == current_user.id,
                )
            )
            .order_by(ChatThread.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .unique()
    )

    output: list[ChatThreadSummary] = []
    for thread in threads:
        last_message = db.scalar(
            select(ChatMessage)
            .where(ChatMessage.thread_id == thread.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(1)
        )
        unread_count = db.scalar(
            select(func.count(ChatMessage.id))
            .where(
                ChatMessage.thread_id == thread.id,
                ChatMessage.sender_id != current_user.id,
                ChatMessage.read_at.is_(None),
            )
        )

        output.append(
            ChatThreadSummary(
                id=thread.id,
                other_participant=UserRead.model_validate(_other_participant(thread, current_user.id)),
                created_at=thread.created_at,
                last_message_content=last_message.content if last_message else None,
                last_message_at=last_message.created_at if last_message else None,
                unread_count=unread_count or 0,
            )
        )

    return output


@router.get("/threads/{thread_id}/messages", response_model=list[ChatMessageRead])
def list_messages(
    thread_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    thread = db.execute(_thread_stmt().where(ChatThread.id == thread_id)).scalars().unique().one_or_none()
    if not thread:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")
    if not _is_participant(thread, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    messages = list(
        db.execute(
            _message_stmt()
            .where(ChatMessage.thread_id == thread_id)
            .order_by(ChatMessage.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .unique()
    )
    return messages


@router.post("/threads/{thread_id}/messages", response_model=ChatMessageRead, status_code=status.HTTP_201_CREATED)
def send_message(
    thread_id: int,
    payload: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    thread = db.execute(_thread_stmt().where(ChatThread.id == thread_id)).scalars().unique().one_or_none()
    if not thread:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")
    if not _is_participant(thread, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message cannot be empty")

    message = ChatMessage(thread_id=thread_id, sender_id=current_user.id, content=content)
    db.add(message)
    db.commit()
    created = db.execute(_message_stmt().where(ChatMessage.id == message.id)).scalars().unique().one_or_none()
    assert created is not None
    return created


@router.post("/threads/{thread_id}/read")
def mark_thread_read(
    thread_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    thread = db.execute(_thread_stmt().where(ChatThread.id == thread_id)).scalars().unique().one_or_none()
    if not thread:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")
    if not _is_participant(thread, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    messages = list(
        db.scalars(
            select(ChatMessage).where(
                ChatMessage.thread_id == thread_id,
                ChatMessage.sender_id != current_user.id,
                ChatMessage.read_at.is_(None),
            )
        )
    )
    now = datetime.utcnow()
    for message in messages:
        message.read_at = now
    db.commit()
    return {"updated": len(messages)}
