from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import engine
from app.models.user import User, UserRole


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _create_bootstrap_admin()


def _create_bootstrap_admin() -> None:
    settings = get_settings()
    if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
        return

    with Session(engine) as db:
        existing = db.scalar(select(User).where(User.email == settings.bootstrap_admin_email))
        if existing:
            return

        admin = User(
            email=settings.bootstrap_admin_email,
            full_name=settings.bootstrap_admin_name,
            hashed_password=hash_password(settings.bootstrap_admin_password),
            role=UserRole.admin,
            is_active=True,
        )
        db.add(admin)
        db.commit()

