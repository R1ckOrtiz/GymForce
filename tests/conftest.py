import os
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

TEST_DB_PATH = Path("test_gym_forge.db")
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.core.security import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.body_metric import BodyMetric  # noqa: E402
from app.models.chat import ChatMessage, ChatThread  # noqa: E402
from app.models.exercise import Exercise  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.models.workout_plan import WorkoutPlan, WorkoutPlanItem  # noqa: E402
from app.models.workout_session import WorkoutSession, WorkoutSessionItem  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        # Explicit cleanup order avoids foreign key issues in SQLite.
        db.execute(delete(ChatMessage))
        db.execute(delete(ChatThread))
        db.execute(delete(WorkoutSessionItem))
        db.execute(delete(WorkoutSession))
        db.execute(delete(WorkoutPlanItem))
        db.execute(delete(WorkoutPlan))
        db.execute(delete(BodyMetric))
        db.execute(delete(Exercise))
        db.execute(delete(User))
        db.commit()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_user():
    with SessionLocal() as db:
        admin = User(
            email="admin@example.com",
            full_name="Admin User",
            hashed_password=hash_password("Admin123!"),
            role=UserRole.admin,
            is_active=True,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        return admin


@pytest.fixture
def admin_token(client: TestClient, admin_user: User):
    response = client.post(
        "/api/v1/auth/token",
        data={"username": admin_user.email, "password": "Admin123!"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
