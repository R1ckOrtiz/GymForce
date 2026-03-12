from datetime import date, timedelta

from tests.conftest import auth_header


def _login(client, email: str, password: str):
    response = client.post(
        "/api/v1/auth/token",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_full_training_flow(client, admin_token):
    coach_payload = {
        "email": "coach@example.com",
        "full_name": "Coach Prime",
        "password": "Coach123!",
        "role": "coach",
    }
    member_payload = {
        "email": "member-flow@example.com",
        "full_name": "Flow Member",
        "password": "Member123!",
        "role": "member",
    }

    coach_resp = client.post("/api/v1/users/", json=coach_payload, headers=auth_header(admin_token))
    member_resp = client.post("/api/v1/users/", json=member_payload, headers=auth_header(admin_token))
    assert coach_resp.status_code == 201, coach_resp.text
    assert member_resp.status_code == 201, member_resp.text
    coach = coach_resp.json()
    member = member_resp.json()

    coach_token = _login(client, coach_payload["email"], coach_payload["password"])
    member_token = _login(client, member_payload["email"], member_payload["password"])

    exercise_ids = []
    for exercise in [
        {"name": "Remada Curvada", "muscle_group": "Costas", "difficulty": "intermediate"},
        {"name": "Levantamento Terra", "muscle_group": "Posterior", "difficulty": "advanced"},
    ]:
        response = client.post("/api/v1/exercises/", json=exercise, headers=auth_header(coach_token))
        assert response.status_code == 201, response.text
        exercise_ids.append(response.json()["id"])

    plan_response = client.post(
        "/api/v1/plans/",
        json={
            "title": "Treino A",
            "member_id": member["id"],
            "coach_id": coach["id"],
            "notes": "Foco em força",
            "items": [
                {
                    "exercise_id": exercise_ids[0],
                    "item_order": 1,
                    "sets": 4,
                    "reps": 8,
                    "rest_seconds": 90,
                },
                {
                    "exercise_id": exercise_ids[1],
                    "item_order": 2,
                    "sets": 5,
                    "reps": 5,
                    "rest_seconds": 120,
                },
            ],
        },
        headers=auth_header(coach_token),
    )
    assert plan_response.status_code == 201, plan_response.text
    plan = plan_response.json()

    session_start_response = client.post(
        "/api/v1/sessions/start",
        json={"plan_id": plan["id"], "notes": "Treino de hoje"},
        headers=auth_header(member_token),
    )
    assert session_start_response.status_code == 201, session_start_response.text
    session = session_start_response.json()
    assert len(session["items"]) == 2

    update_items_response = client.patch(
        f"/api/v1/sessions/{session['id']}/items",
        json=[
            {"item_order": 1, "actual_sets": 4, "actual_reps": 8, "load_kg": 60},
            {"item_order": 2, "actual_sets": 5, "actual_reps": 5, "load_kg": 100},
        ],
        headers=auth_header(member_token),
    )
    assert update_items_response.status_code == 200, update_items_response.text

    complete_response = client.patch(
        f"/api/v1/sessions/{session['id']}/complete",
        json={"perceived_exertion": 8, "notes": "Execução sólida"},
        headers=auth_header(member_token),
    )
    assert complete_response.status_code == 200, complete_response.text
    completed = complete_response.json()
    assert completed["status"] == "completed"
    assert completed["perceived_exertion"] == 8

    today = date.today()
    metric_1 = client.post(
        "/api/v1/metrics/",
        json={"measured_at": str(today - timedelta(days=10)), "weight_kg": 81.4},
        headers=auth_header(member_token),
    )
    metric_2 = client.post(
        "/api/v1/metrics/",
        json={"measured_at": str(today), "weight_kg": 79.8},
        headers=auth_header(member_token),
    )
    assert metric_1.status_code == 201, metric_1.text
    assert metric_2.status_code == 201, metric_2.text

    dashboard_response = client.get("/api/v1/metrics/dashboard/me", headers=auth_header(member_token))
    assert dashboard_response.status_code == 200, dashboard_response.text
    dashboard = dashboard_response.json()
    assert dashboard["sessions_last_30_days"] == 1
    assert dashboard["completed_sessions_last_30_days"] == 1
    assert dashboard["adherence_pct_last_30_days"] == 100.0
    assert dashboard["last_weight_kg"] == 79.8
    assert dashboard["weight_change_30_days"] == -1.6

