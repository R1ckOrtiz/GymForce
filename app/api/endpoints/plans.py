from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.exercise import Exercise
from app.models.user import User, UserRole
from app.models.workout_plan import WorkoutPlan, WorkoutPlanItem
from app.schemas.workout_plan import WorkoutPlanCreate, WorkoutPlanRead

router = APIRouter()


def _plan_stmt() -> Select[tuple[WorkoutPlan]]:
    return (
        select(WorkoutPlan)
        .options(joinedload(WorkoutPlan.member), joinedload(WorkoutPlan.coach), joinedload(WorkoutPlan.items).joinedload(WorkoutPlanItem.exercise))
        .order_by(WorkoutPlan.created_at.desc())
    )


def _get_plan_with_relationships(db: Session, plan_id: int) -> WorkoutPlan | None:
    return db.execute(_plan_stmt().where(WorkoutPlan.id == plan_id)).scalars().unique().one_or_none()


@router.post("/", response_model=WorkoutPlanRead, status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: WorkoutPlanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.coach)),
):
    member = db.get(User, payload.member_id)
    if not member or member.role != UserRole.member:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="member_id must reference a member user")

    coach_id = payload.coach_id or current_user.id
    coach = db.get(User, coach_id)
    if not coach or coach.role not in {UserRole.coach, UserRole.admin}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="coach_id must reference a coach or admin")

    exercise_ids = [item.exercise_id for item in payload.items]
    exercises = list(db.scalars(select(Exercise).where(Exercise.id.in_(exercise_ids))))
    if len(exercises) != len(set(exercise_ids)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="One or more exercises were not found")

    plan = WorkoutPlan(
        title=payload.title,
        member_id=payload.member_id,
        coach_id=coach_id,
        notes=payload.notes,
        is_active=True,
    )
    db.add(plan)
    db.flush()

    for item in payload.items:
        plan_item = WorkoutPlanItem(
            plan_id=plan.id,
            exercise_id=item.exercise_id,
            item_order=item.item_order,
            sets=item.sets,
            reps=item.reps,
            rest_seconds=item.rest_seconds,
        )
        db.add(plan_item)

    db.commit()
    created = _get_plan_with_relationships(db, plan.id)
    assert created is not None
    return created


@router.get("/me", response_model=list[WorkoutPlanRead])
def list_my_plans(
    limit: int = Query(default=30, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = _plan_stmt().limit(limit).offset(offset)
    if current_user.role == UserRole.member:
        stmt = stmt.where(WorkoutPlan.member_id == current_user.id)
    elif current_user.role == UserRole.coach:
        stmt = stmt.where(WorkoutPlan.coach_id == current_user.id)

    return list(db.scalars(stmt).unique())


@router.get("/{plan_id}", response_model=WorkoutPlanRead)
def get_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    plan = _get_plan_with_relationships(db, plan_id)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    if current_user.role == UserRole.member and plan.member_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return plan


@router.post("/{plan_id}/deactivate", response_model=WorkoutPlanRead)
def deactivate_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.admin, UserRole.coach)),
):
    plan = db.get(WorkoutPlan, plan_id)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    plan.is_active = False
    db.commit()
    updated = _get_plan_with_relationships(db, plan.id)
    assert updated is not None
    return updated
