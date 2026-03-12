from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.body_metric import BodyMetric
from app.models.user import User, UserRole
from app.models.workout_session import SessionStatus, WorkoutSession
from app.schemas.body_metric import BodyMetricCreate, BodyMetricRead, DashboardSummary

router = APIRouter()


def _resolve_target_member_id(current_user: User, payload_member_id: str | None) -> str:
    if current_user.role == UserRole.member:
        if payload_member_id and payload_member_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Members can only write their own metrics")
        return current_user.id
    return payload_member_id or current_user.id


def _ensure_member(db: Session, member_id: str) -> None:
    member = db.get(User, member_id)
    if not member or member.role != UserRole.member:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target user must be a member")


@router.post("/", response_model=BodyMetricRead, status_code=status.HTTP_201_CREATED)
def create_metric(
    payload: BodyMetricCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    member_id = _resolve_target_member_id(current_user, payload.member_id)
    _ensure_member(db, member_id)

    metric = BodyMetric(
        member_id=member_id,
        measured_at=payload.measured_at,
        weight_kg=payload.weight_kg,
        body_fat_pct=payload.body_fat_pct,
        muscle_mass_kg=payload.muscle_mass_kg,
        notes=payload.notes,
    )
    db.add(metric)
    db.commit()
    db.refresh(metric)
    return metric


@router.get("/me", response_model=list[BodyMetricRead])
def list_my_metrics(
    limit: int = Query(default=30, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(BodyMetric)
        .where(BodyMetric.member_id == current_user.id)
        .order_by(BodyMetric.measured_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt))


@router.get("/dashboard/me", response_model=DashboardSummary)
def my_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != UserRole.member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dashboard endpoint is for members")

    thirty_days_ago_dt = datetime.utcnow() - timedelta(days=30)
    thirty_days_ago_date = date.today() - timedelta(days=30)

    sessions = list(
        db.scalars(
            select(WorkoutSession).where(
                WorkoutSession.member_id == current_user.id,
                WorkoutSession.started_at >= thirty_days_ago_dt,
            )
        )
    )
    total_sessions = len(sessions)
    completed_sessions = len([s for s in sessions if s.status == SessionStatus.completed])
    adherence = round((completed_sessions / total_sessions) * 100, 2) if total_sessions else 0.0

    metrics = list(
        db.scalars(
            select(BodyMetric)
            .where(
                BodyMetric.member_id == current_user.id,
                BodyMetric.measured_at >= thirty_days_ago_date,
            )
            .order_by(BodyMetric.measured_at.asc())
        )
    )

    last_weight = metrics[-1].weight_kg if metrics else None
    weight_change = round(metrics[-1].weight_kg - metrics[0].weight_kg, 2) if len(metrics) >= 2 else None

    return DashboardSummary(
        sessions_last_30_days=total_sessions,
        completed_sessions_last_30_days=completed_sessions,
        adherence_pct_last_30_days=adherence,
        last_weight_kg=last_weight,
        weight_change_30_days=weight_change,
    )

