from tests.conftest import auth_header


def _register_and_login_member(client, email: str):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Member",
            "password": "Strong123!",
        },
    )
    assert response.status_code == 201, response.text

    login = client.post(
        "/api/v1/auth/token",
        data={"username": email, "password": "Strong123!"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def test_member_cannot_create_exercise(client):
    member_token = _register_and_login_member(client, "member-ex@example.com")
    response = client.post(
        "/api/v1/exercises/",
        json={
            "name": "Supino Reto",
            "muscle_group": "Peito",
            "difficulty": "beginner",
        },
        headers=auth_header(member_token),
    )
    assert response.status_code == 403


def test_admin_can_create_and_list_exercises(client, admin_token):
    create_response = client.post(
        "/api/v1/exercises/",
        json={
            "name": "Agachamento Livre",
            "muscle_group": "Pernas",
            "description": "Com barra olímpica",
            "difficulty": "intermediate",
        },
        headers=auth_header(admin_token),
    )
    assert create_response.status_code == 201, create_response.text
    created = create_response.json()
    assert created["name"] == "Agachamento Livre"

    list_response = client.get("/api/v1/exercises/", headers=auth_header(admin_token))
    assert list_response.status_code == 200, list_response.text
    exercises = list_response.json()
    assert len(exercises) == 1
    assert exercises[0]["muscle_group"] == "Pernas"

