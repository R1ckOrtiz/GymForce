from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.workout_plan import WorkoutPlan, WorkoutPlanItem
from app.models.workout_session import SessionStatus, WorkoutSession, WorkoutSessionItem
from app.schemas.workout_session import (
    WorkoutSessionCompleteUpdate,
    WorkoutSessionItemUpdate,
    WorkoutSessionRead,
    WorkoutSessionStartCreate,
)

router = APIRouter()


def _session_stmt() -> Select[tuple[WorkoutSession]]:
    return (
        select(WorkoutSession)
        .options(
            joinedload(WorkoutSession.member),
            joinedload(WorkoutSession.items).joinedload(WorkoutSessionItem.exercise),
        )
        .order_by(WorkoutSession.started_at.desc())
    )


def _get_session(db: Session, session_id: int) -> WorkoutSession | None:
    return db.execute(_session_stmt().where(WorkoutSession.id == session_id)).scalars().unique().one_or_none()


def _validate_target_member(db: Session, member_id: str) -> User:
    member = db.get(User, member_id)
    if not member or member.role != UserRole.member:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target user must be a member")
    return member


def _can_access(current_user: User, target_member_id: str) -> bool:
    if current_user.role in {UserRole.admin, UserRole.coach}:
        return True
    return current_user.id == target_member_id


@router.post("/start", response_model=WorkoutSessionRead, status_code=status.HTTP_201_CREATED)
def start_session(
    payload: WorkoutSessionStartCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    target_member_id = payload.member_id or current_user.id

    if not _can_access(current_user, target_member_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot start sessions for other users")

    _validate_target_member(db, target_member_id)

    plan: WorkoutPlan | None = None
    if payload.plan_id:
        plan = (
            db.execute(
                select(WorkoutPlan)
                .options(joinedload(WorkoutPlan.items))
                .where(WorkoutPlan.id == payload.plan_id)
            )
            .scalars()
            .unique()
            .one_or_none()
        )
        if not plan or plan.member_id != target_member_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="plan_id does not belong to target member")

    session = WorkoutSession(
        member_id=target_member_id,
        plan_id=payload.plan_id,
        status=SessionStatus.scheduled,
        notes=payload.notes,
    )
    db.add(session)
    db.flush()

    if payload.items:
        source_items = payload.items
        for item in source_items:
            db.add(
                WorkoutSessionItem(
                    session_id=session.id,
                    exercise_id=item.exercise_id,
                    item_order=item.item_order,
                    planned_sets=item.planned_sets,
                    planned_reps=item.planned_reps,
                )
            )
    elif plan:
        for item in plan.items:
            db.add(
                WorkoutSessionItem(
                    session_id=session.id,
                    exercise_id=item.exercise_id,
                    item_order=item.item_order,
                    planned_sets=item.sets,
                    planned_reps=item.reps,
                )
            )

    db.commit()
    created = _get_session(db, session.id)
    assert created is not None
    return created


@router.patch("/{session_id}/items", response_model=WorkoutSessionRead)
def update_session_items(
    session_id: int,
    payload: list[WorkoutSessionItemUpdate],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session_obj = _get_session(db, session_id)
    if not session_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if not _can_access(current_user, session_obj.member_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    item_map = {item.item_order: item for item in session_obj.items}
    for patch in payload:
        target = item_map.get(patch.item_order)
        if not target:
            continue
        target.actual_sets = patch.actual_sets
        target.actual_reps = patch.actual_reps
        target.load_kg = patch.load_kg

    db.commit()
    updated = _get_session(db, session_id)
    assert updated is not None
    return updated


@router.patch("/{session_id}/complete", response_model=WorkoutSessionRead)
def complete_session(
    session_id: int,
    payload: WorkoutSessionCompleteUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session_obj = db.get(WorkoutSession, session_id)
    if not session_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if not _can_access(current_user, session_obj.member_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    session_obj.status = SessionStatus.completed
    session_obj.ended_at = datetime.utcnow()
    session_obj.perceived_exertion = payload.perceived_exertion
    if payload.notes is not None:
        session_obj.notes = payload.notes

    db.commit()
    updated = _get_session(db, session_id)
    assert updated is not None
    return updated


@router.get("/me", response_model=list[WorkoutSessionRead])
def list_my_sessions(
    limit: int = Query(default=30, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = _session_stmt().limit(limit).offset(offset).where(WorkoutSession.member_id == current_user.id)
    return list(db.scalars(stmt).unique())


@router.get("/", response_model=list[WorkoutSessionRead])
def list_all_sessions(
    member_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.admin, UserRole.coach)),
):
    stmt = _session_stmt().limit(limit).offset(offset)
    if member_id:
        stmt = stmt.where(WorkoutSession.member_id == member_id)
    return list(db.scalars(stmt).unique())
