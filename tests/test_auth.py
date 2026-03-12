from tests.conftest import auth_header


def test_register_login_and_read_me(client):
    register_payload = {
        "email": "member1@example.com",
        "full_name": "Member One",
        "password": "Strong123!",
        "role": "admin",
    }
    register_response = client.post("/api/v1/auth/register", json=register_payload)
    assert register_response.status_code == 201, register_response.text
    registered = register_response.json()
    assert registered["email"] == "member1@example.com"
    assert registered["role"] == "member"

    login_response = client.post(
        "/api/v1/auth/token",
        data={"username": register_payload["email"], "password": register_payload["password"]},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200, login_response.text
    token = login_response.json()["access_token"]

    me_response = client.get("/api/v1/users/me", headers=auth_header(token))
    assert me_response.status_code == 200, me_response.text
    me = me_response.json()
    assert me["full_name"] == "Member One"
    assert me["role"] == "member"

